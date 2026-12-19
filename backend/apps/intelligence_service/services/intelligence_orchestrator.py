# backend/apps/intelligence_service/services/intelligence_orchestrator.py
from typing import List, Dict, Optional
from shared.interfaces import (
    LLMServiceInterface,
    EmbeddingServiceInterface,
    NERServiceInterface,
    RerankerServiceInterface,
)
from apps.knowledge_service.services import KnowledgeService
from apps.catalog_service.selectors import MaterialSelector
from apps.pricing_service.services import PricingService
from apps.pricing_service.selectors import PricingSelector
from ..dtos import PipelineInputDTO, PipelineResponseDTO, PreprocessingOutputDTO
from ..pipelines.stages import (
    PreprocessingPipeline,
    ClassificationPipeline,
    ExtractionPipeline,
    RerankingPipeline,
)
from ..cache.matching_cache import IntelligenceCache


class IntelligenceOrchestrator:
    def __init__(
        self,
        llm_service: LLMServiceInterface,
        embedding_service: EmbeddingServiceInterface,
        ner_service: NERServiceInterface,
        reranker_service: RerankerServiceInterface,
        knowledge_service: KnowledgeService,
        material_selector: MaterialSelector,
        pricing_service: Optional[PricingService] = None,
        cache_service: Optional[IntelligenceCache] = None,
    ):
        self.preprocessing_pipe = PreprocessingPipeline(knowledge_service)
        self.classification_pipe = ClassificationPipeline(
            embedding_service, knowledge_service.selector, llm_service
        )
        self.extraction_pipe = ExtractionPipeline(ner_service, llm_service)
        self.reranking_pipe = RerankingPipeline(reranker_service)

        self.embedding_service = embedding_service
        self.material_selector = material_selector
        self.knowledge_service = knowledge_service
        self.pricing_service = pricing_service or PricingService(selector=PricingSelector())
        self.cache = cache_service or IntelligenceCache()

    def process_bom_description(
        self,
        input_dto: PipelineInputDTO,
        precomputed_vector: Optional[List[float]] = None,
        target_unit: Optional[str] = None,
    ) -> PipelineResponseDTO:
        preprocessed = self.preprocessing_pipe.execute(input_dto)

        # 1. Consultar caché de resultados completos si no es un vector recién precomputado
        if precomputed_vector is None:
            cached_payload = self.cache.get_match_result(preprocessed.normalized_text, input_dto.limit)
            if cached_payload is not None:
                cached_payload["consulta"] = input_dto.raw_description
                return PipelineResponseDTO(**cached_payload)

        # 2. Obtener embedding (desde parámetro, caché Redis o BGE-M3)
        query_vector = precomputed_vector or self._get_or_compute_embedding(preprocessed.normalized_text)

        # 3. Clasificación por centroide vectorial + fallback condicional
        classification = self.classification_pipe.execute(preprocessed, query_vector=query_vector)

        category_dto = None
        if classification.category_id is not None:
            category_dto = self.knowledge_service.repository.get_category_by_id(classification.category_id)

        # 4. Extracción técnica (GLiNER + fallback condicional Qwen)
        extraction = self.extraction_pipe.execute(classification, category_dto)

        # 5. Recuperación Híbrida (pgvector HNSW + tsvector GIN con RRF)
        candidates = self.material_selector.find_hybrid_candidates(
            normalized_text=preprocessed.normalized_text,
            target_embedding=query_vector,
            limit=40,
        )

        # 6. Compatibilidad técnica dura + Reranking BGE-Reranker (Top-15)
        final_results = self.reranking_pipe.execute(
            query=preprocessed.normalized_text,
            candidates=candidates,
            target_attributes=extraction.attributes,
            target_unit=target_unit,
            limit=input_dto.limit,
        )

        # 7. Enriquecimiento económico en lote (sin penalizar materiales nuevos sin historial)
        if final_results:
            candidate_ids = [c.material_id for c in final_results]
            pricing_map = self.pricing_service.calculate_suggested_pricing_batch(candidate_ids)
            for cand in final_results:
                p_dto = pricing_map.get(cand.material_id)
                if p_dto:
                    cand.pricing_info = p_dto.model_dump(mode="json")

        response_dto = PipelineResponseDTO(
            consulta=input_dto.raw_description,
            consulta_normalizada=preprocessed.normalized_text,
            categoria_identificada=classification.category_name,
            atributos_extraidos=extraction.attributes,
            resultados=final_results,
        )
        self.cache.set_match_result(
            preprocessed.normalized_text,
            input_dto.limit,
            response_dto.model_dump(mode="json"),
        )
        return response_dto

    def process_bom_batch(
        self,
        raw_descriptions: List[str],
        limit: int = 5,
        target_units: Optional[List[Optional[str]]] = None,
    ) -> List[PipelineResponseDTO]:
        """
        Procesa un lote BOM optimizando hardware:
        1. Normaliza todas las filas.
        2. Deduplica pares (descripción normalizada, unidad).
        3. Vectoriza en una sola llamada batch los textos ausentes en Redis.
        """
        if not raw_descriptions:
            return []

        units_list = target_units if target_units and len(target_units) == len(raw_descriptions) else [None] * len(raw_descriptions)
        normalized_list = [self.knowledge_service.normalize_units(text) for text in raw_descriptions]
        unique_normalized = list(dict.fromkeys(normalized_list))

        vectors_by_norm: Dict[str, List[float]] = {}
        missing_for_batch: List[str] = []

        for norm_text in unique_normalized:
            cached_vec = self.cache.get_embedding(norm_text)
            if cached_vec is not None:
                vectors_by_norm[norm_text] = cached_vec
            else:
                missing_for_batch.append(norm_text)

        if missing_for_batch:
            BATCH_SIZE = 16
            computed_vectors: List[List[float]] = []
            for start in range(0, len(missing_for_batch), BATCH_SIZE):
                chunk = missing_for_batch[start : start + BATCH_SIZE]
                computed_vectors.extend(self.embedding_service.get_embeddings_batch(chunk))

            for norm_text, vec in zip(missing_for_batch, computed_vectors):
                vectors_by_norm[norm_text] = vec
                # No cachear vectores dummy de fallback (ej. [0.01, 0.01, ...])
                if vec and len(set(vec[:16])) > 1:
                    self.cache.set_embedding(norm_text, vec)

        unique_keys = list(dict.fromkeys(zip(normalized_list, units_list)))
        unique_results: Dict[tuple, PipelineResponseDTO] = {}
        for norm_text, uom in unique_keys:
            unique_results[(norm_text, uom)] = self.process_bom_description(
                input_dto=PipelineInputDTO(raw_description=norm_text, limit=limit),
                precomputed_vector=vectors_by_norm[norm_text],
                target_unit=uom,
            )

        aligned_responses: List[PipelineResponseDTO] = []
        for raw_text, norm_text, uom in zip(raw_descriptions, normalized_list, units_list):
            base_res = unique_results[(norm_text, uom)].model_copy(deep=True)
            base_res.consulta = raw_text
            aligned_responses.append(base_res)

        return aligned_responses

    def _get_or_compute_embedding(self, normalized_text: str) -> List[float]:
        cached_vec = self.cache.get_embedding(normalized_text)
        if cached_vec is not None:
            return cached_vec
        vec = self.embedding_service.get_embedding(normalized_text)
        self.cache.set_embedding(normalized_text, vec)
        return vec

    def get_text_embedding(self, raw_text: str) -> List[float]:
        normalized_text = self.knowledge_service.normalize_units(raw_text)
        return self._get_or_compute_embedding(normalized_text)

    def get_batch_embeddings(self, raw_texts: List[str]) -> List[List[float]]:
        normalized_texts = [self.knowledge_service.normalize_units(t) for t in raw_texts]
        return self.embedding_service.get_embeddings_batch(normalized_texts)