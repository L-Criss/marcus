# backend/apps/intelligence_service/services/intelligence_orchestrator.py
import hashlib
import json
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
from apps.business_rules_service.selectors import BusinessRuleSelector
from apps.business_rules_service.services import BusinessRuleMatcherService
from ml_services.registry import ModelRegistry
from ..dtos import PipelineInputDTO, PipelineResponseDTO
from ..pipelines.stages import (
    PreprocessingPipeline,
    ClassificationPipeline,
    ExtractionPipeline,
    RerankingPipeline,
)
from ..cache.matching_cache import IntelligenceCache
from ..telemetry.profiler import StageProfiler
from ..strategies.qwen_direct import QwenDirectMatchStrategy
from .context_builder import TenantContextBuilder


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

    @staticmethod
    def _build_context_signature(
        strategy: str,
        active_rules: list,
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
    ) -> tuple[str, dict]:
        try:
            profile = ModelRegistry().config.active_profile
        except Exception:
            profile = {}
        rules_sig = [
            {"k": r.clave_columna, "m": r.modo_coincidencia, "p": r.prioridad}
            for r in active_rules
        ]
        raw = json.dumps(
            {
                "strategy": strategy,
                "profile": profile,
                "rules": rules_sig,
                "centro": (centro_filter or "").upper().strip(),
                "almacen": (almacen_filter or "").upper().strip(),
                "sin_alm": bool(incluir_sin_almacen),
            },
            sort_keys=True,
        )
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16], profile

    def process_bom_description(
        self,
        input_dto: PipelineInputDTO,
        precomputed_vector: Optional[List[float]] = None,
        target_unit: Optional[str] = None,
        strategy: str = "funnel_hybrid",
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
        rule_ids: Optional[List[int]] = None,
    ) -> tuple[PipelineResponseDTO, dict]:
        profiler = StageProfiler()
        active_rules = BusinessRuleSelector().list_rules(
            only_active=True,
            rule_ids=rule_ids if rule_ids is not None else None,
        )
        context_sig, model_profile = self._build_context_signature(
            strategy,
            active_rules,
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
        )

        with profiler.stage("preprocessing"):
            preprocessed = self.preprocessing_pipe.execute(input_dto)

        if precomputed_vector is None:
            cached_payload = self.cache.get_match_result(
                preprocessed.normalized_text,
                input_dto.limit,
                context_signature=context_sig,
            )
            if cached_payload is not None:
                cached_payload["consulta"] = input_dto.raw_description
                telemetry = profiler.finalize()
                telemetry.update(
                    {
                        "strategy": strategy,
                        "model_profile": model_profile,
                        "context_signature": context_sig,
                        "cache_hit": True,
                        "canonical_filter_used": False,
                        "canonical_fallback_used": False,
                        "candidates_count": len(cached_payload.get("resultados", [])),
                    }
                )
                return PipelineResponseDTO(**cached_payload), telemetry

        query_rule_values: Dict[str, str] = {}
        if active_rules:
            with profiler.stage("business_rules_extract"):
                rule_matcher = BusinessRuleMatcherService(
                    ner_service=self.extraction_pipe.ner_service
                )
                query_rule_values = rule_matcher.extract_query_rule_values(
                    rules=active_rules,
                    query_text=input_dto.raw_description,
                    query_attrs=None,
                )

        if strategy == "qwen_direct":
            direct = QwenDirectMatchStrategy(
                llm_service=self.classification_pipe.llm_service,
                material_selector=self.material_selector,
            )
            business_context = TenantContextBuilder(
                knowledge_selector=self.knowledge_service.selector
            ).build_llm_context(canonical_filters=query_rule_values or None)

            with profiler.stage("qwen_direct_match"):
                response_dto = direct.match(
                    input_dto=input_dto,
                    normalized_text=preprocessed.normalized_text,
                    canonical_filters=query_rule_values or None,
                    business_context=business_context,
                )
            profiler.meta.update(direct.last_meta)
            telemetry = profiler.finalize()
            telemetry.update(
                {
                    "strategy": strategy,
                    "model_profile": model_profile,
                    "context_signature": context_sig,
                    "cache_hit": False,
                    "canonical_filter_used": bool(direct.last_meta.get("canonical_filter_used", False)),
                    "canonical_fallback_used": bool(direct.last_meta.get("canonical_fallback_used", False)),
                    "candidates_count": len(response_dto.resultados),
                }
            )
            return response_dto, telemetry

        with profiler.stage("embedding"):
            query_vector = precomputed_vector or self._get_or_compute_embedding(
                preprocessed.normalized_text
            )

        with profiler.stage("classification"):
            classification = self.classification_pipe.execute(
                preprocessed, query_vector=query_vector
            )

        category_dto = None
        if classification.category_id is not None:
            category_dto = self.knowledge_service.repository.get_category_by_id(
                classification.category_id
            )

        with profiler.stage("ner_extraction"):
            extraction = self.extraction_pipe.execute(classification, category_dto)

        with profiler.stage("hybrid_retrieval"):
            candidates, filter_used, fallback_used = (
                self.material_selector.find_hybrid_candidates(
                    normalized_text=preprocessed.normalized_text,
                    target_embedding=query_vector,
                    limit=40,
                    canonical_filters=query_rule_values or None,
                    centro_filter=centro_filter,
                    almacen_filter=almacen_filter,
                    incluir_sin_almacen=incluir_sin_almacen,
                )
            )

        with profiler.stage("reranking"):
            final_results = self.reranking_pipe.execute(
                query=preprocessed.normalized_text,
                candidates=candidates,
                target_attributes=extraction.attributes,
                target_unit=target_unit,
                limit=input_dto.limit,
            )

        with profiler.stage("pricing"):
            if final_results:
                candidate_ids = [c.material_id for c in final_results]
                pricing_map = self.pricing_service.calculate_suggested_pricing_batch(
                    candidate_ids
                )
                for cand in final_results:
                    p_dto = pricing_map.get(cand.material_id)
                    if p_dto:
                        cand.pricing_info = p_dto.model_dump(mode="json")

        response_dto = PipelineResponseDTO(
            consulta=input_dto.raw_description,
            consulta_normalizada=preprocessed.normalized_text,
            categoria_identificada=classification.category_name,
            atributos_extraidos={**extraction.attributes, **query_rule_values},
            resultados=final_results,
        )
        self.cache.set_match_result(
            preprocessed.normalized_text,
            input_dto.limit,
            response_dto.model_dump(mode="json"),
            context_signature=context_sig,
        )

        telemetry = profiler.finalize()
        telemetry.update(
            {
                "strategy": strategy,
                "model_profile": model_profile,
                "context_signature": context_sig,
                "cache_hit": False,
                "canonical_filter_used": filter_used,
                "canonical_fallback_used": fallback_used,
                "candidates_count": len(final_results),
            }
        )
        return response_dto, telemetry

    def process_bom_batch(
        self,
        raw_descriptions: List[str],
        limit: int = 5,
        target_units: Optional[List[Optional[str]]] = None,
        strategy: str = "funnel_hybrid",
    ) -> List[PipelineResponseDTO]:
        if not raw_descriptions:
            return []

        units_list = (
            target_units
            if target_units and len(target_units) == len(raw_descriptions)
            else [None] * len(raw_descriptions)
        )
        normalized_list = [self.knowledge_service.normalize_units(text) for text in raw_descriptions]
        unique_normalized = list(dict.fromkeys(normalized_list))

        vectors_by_norm: Dict[str, List[float]] = {}
        missing_for_batch: List[str] = []

        if strategy == "funnel_hybrid":
            for norm_text in unique_normalized:
                cached_vec = self.cache.get_embedding(norm_text)
                if cached_vec is not None:
                    vectors_by_norm[norm_text] = cached_vec
                else:
                    missing_for_batch.append(norm_text)

            if missing_for_batch:
                batch_size = 16
                computed_vectors: List[List[float]] = []
                for start in range(0, len(missing_for_batch), batch_size):
                    chunk = missing_for_batch[start : start + batch_size]
                    computed_vectors.extend(self.embedding_service.get_embeddings_batch(chunk))

                for norm_text, vec in zip(missing_for_batch, computed_vectors):
                    vectors_by_norm[norm_text] = vec
                    if vec and len(set(vec[:16])) > 1:
                        self.cache.set_embedding(norm_text, vec)

        unique_keys = list(dict.fromkeys(zip(normalized_list, units_list)))
        unique_results: Dict[tuple, PipelineResponseDTO] = {}
        for norm_text, uom in unique_keys:
            res_dto, _ = self.process_bom_description(
                input_dto=PipelineInputDTO(raw_description=norm_text, limit=limit),
                precomputed_vector=vectors_by_norm.get(norm_text),
                target_unit=uom,
                strategy=strategy,
            )
            unique_results[(norm_text, uom)] = res_dto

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
        if vec and len(set(vec[:16])) > 1:
            self.cache.set_embedding(normalized_text, vec)
        return vec

    def get_text_embedding(self, raw_text: str) -> List[float]:
        normalized_text = self.knowledge_service.normalize_units(raw_text)
        return self._get_or_compute_embedding(normalized_text)

    def get_batch_embeddings(self, raw_texts: List[str]) -> List[List[float]]:
        normalized_texts = [self.knowledge_service.normalize_units(t) for t in raw_texts]
        return self.embedding_service.get_embeddings_batch(normalized_texts)