# backend/apps/intelligence_service/pipelines/stages.py
import re
from typing import List, Dict, Any, Optional
import numpy as np
from shared.interfaces import (
    LLMServiceInterface,
    EmbeddingServiceInterface,
    NERServiceInterface,
    RerankerServiceInterface,
)
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.knowledge_service.dtos import CategoryDTO
from apps.catalog_service.dtos import MaterialSearchResultDTO
from ..dtos import (
    PipelineInputDTO,
    PreprocessingOutputDTO,
    ClassificationOutputDTO,
    ExtractionOutputDTO,
    ScoredCandidateDTO,
)


class PreprocessingPipeline:
    """Etapa 1: Normalización determinista de unidades, abreviaturas y sinónimos."""

    def __init__(self, knowledge_service: KnowledgeService):
        self.knowledge_service = knowledge_service

    def execute(self, input_dto: PipelineInputDTO) -> PreprocessingOutputDTO:
        normalized = self.knowledge_service.normalize_units(input_dto.raw_description)
        return PreprocessingOutputDTO(
            original_text=input_dto.raw_description,
            normalized_text=normalized,
        )


class ClassificationPipeline:
    """Etapa 2: Clasificación de familia por centroides vectoriales/tokens con fallback condicional a Qwen."""

    def __init__(
        self,
        embedding_service: EmbeddingServiceInterface,
        knowledge_selector: KnowledgeSelector,
        llm_service: Optional[LLMServiceInterface] = None,
    ):
        self.embedding_service = embedding_service
        self.knowledge_selector = knowledge_selector
        self.llm_service = llm_service

    def execute(
        self,
        preprocessed: PreprocessingOutputDTO,
        query_vector: Optional[List[float]] = None,
    ) -> ClassificationOutputDTO:
        categories = self.knowledge_selector.list_all_categories()
        if not categories:
            return ClassificationOutputDTO(
                normalized_text=preprocessed.normalized_text,
                category_name="SIN CATEGORÍA",
                category_id=None,
                confidence=0.0,
            )

        best_cat: Optional[CategoryDTO] = None
        best_score = 0.0

        # 1. Clasificación ultrarrápida por centroide vectorial en memoria
        if query_vector is not None:
            q_vec = np.array(query_vector, dtype=np.float32)
            q_norm = np.linalg.norm(q_vec)
            if q_norm > 0:
                for cat in categories:
                    if cat.centroid_embedding:
                        c_vec = np.array(cat.centroid_embedding, dtype=np.float32)
                        c_norm = np.linalg.norm(c_vec)
                        if c_norm > 0:
                            sim = float(np.dot(q_vec, c_vec) / (q_norm * c_norm))
                            if sim > best_score:
                                best_score = sim
                                best_cat = cat

        # 2. Respaldo léxico si no hay centroides calculados aún
        if best_cat is None or best_score < 0.65:
            text_tokens = set(re.findall(r"[A-Z0-9]+", preprocessed.normalized_text.upper()))
            for cat in categories:
                cat_tokens = set(re.findall(r"[A-Z0-9]+", cat.nombre.upper()))
                if cat_tokens:
                    overlap = len(text_tokens & cat_tokens) / len(cat_tokens)
                    if overlap > best_score:
                        best_score = overlap
                        best_cat = cat

        if best_cat and best_score >= 0.55:
            return ClassificationOutputDTO(
                normalized_text=preprocessed.normalized_text,
                category_name=best_cat.nombre,
                category_id=best_cat.id,
                confidence=round(best_score, 3),
            )

        # 3. Fallback condicional a Qwen solo cuando hay ambigüedad real
        if self.llm_service and len(categories) <= 50:
            cat_names = [c.nombre for c in categories]
            schema = {
                "type": "object",
                "properties": {"category_name": {"type": "string"}},
                "required": ["category_name"],
            }
            prompt = (
                f"Clasifica este material industrial en UNA de estas categorías exactas: {cat_names}.\n"
                f"Material: {preprocessed.normalized_text}"
            )
            res = self.llm_service.generate_structured(prompt=prompt, response_schema=schema)
            chosen = str(res.get("category_name", "")).upper().strip()
            matched_cat = next((c for c in categories if c.nombre.upper() == chosen), None)
            if matched_cat:
                return ClassificationOutputDTO(
                    normalized_text=preprocessed.normalized_text,
                    category_name=matched_cat.nombre,
                    category_id=matched_cat.id,
                    confidence=0.70,
                )

        return ClassificationOutputDTO(
            normalized_text=preprocessed.normalized_text,
            category_name="GENERAL",
            category_id=None,
            confidence=0.0,
        )


class ExtractionPipeline:
    """Etapa 3: Extracción NER ligera con GLiNER y fallback condicional a Qwen."""

    DEFAULT_LABELS = ["diametro", "presion", "material", "norma", "longitud", "voltaje", "potencia"]

    def __init__(self, ner_service: NERServiceInterface, llm_service: LLMServiceInterface):
        self.ner_service = ner_service
        self.llm_service = llm_service

    def execute(
        self,
        classification: ClassificationOutputDTO,
        category_dto: Optional[CategoryDTO] = None,
    ) -> ExtractionOutputDTO:
        labels = self.DEFAULT_LABELS
        required_fields: List[str] = []

        if category_dto and category_dto.schema_atributos:
            schema_fields = category_dto.schema_atributos.get("campos") or category_dto.schema_atributos.get("required")
            if isinstance(schema_fields, list) and schema_fields:
                labels = schema_fields
            required_fields = category_dto.schema_atributos.get("required", [])

        entities = self.ner_service.extract_entities(classification.normalized_text, labels)
        extracted: Dict[str, Any] = {}
        for ent in entities:
            label = ent.get("label")
            val = ent.get("text")
            if label and val and label not in extracted:
                extracted[label] = val.upper().strip()

        missing_required = [f for f in required_fields if f not in extracted]
        if missing_required:
            schema = {
                "type": "object",
                "properties": {field: {"type": "string"} for field in labels},
            }
            prompt = (
                f"Extrae los atributos técnicos {labels} de la siguiente descripción normalizada "
                f"de material industrial. Si un atributo no está presente, omítelo.\n"
                f"Descripción: {classification.normalized_text}"
            )
            llm_data = self.llm_service.generate_structured(prompt=prompt, response_schema=schema)
            if isinstance(llm_data, dict):
                for k, v in llm_data.items():
                    if v and k not in extracted:
                        extracted[k] = str(v).upper().strip()

        return ExtractionOutputDTO(
            category_name=classification.category_name,
            category_id=classification.category_id,
            attributes=extracted,
        )


class RerankingPipeline:
    """Etapa 4 y 5: Matriz de Compatibilidad Técnica Dura + Cross-Encoder Reranking (Top-15)."""

    UNIT_EQUIVALENCES = {
        "UND": {"UND", "UN", "PZ", "PZA", "EA", "PC", "UNIDAD"},
        "M": {"M", "MT", "MTS", "METRO", "METROS"},
        "KG": {"KG", "KGS", "KILO", "KILOGRAMO"},
        "L": {"L", "LT", "LTS", "LITRO", "LITROS"},
        "GL": {"GL", "GAL", "GALON"},
    }

    def __init__(self, reranker_service: RerankerServiceInterface):
        self.reranker_service = reranker_service

    def execute(
        self,
        query: str,
        candidates: List[MaterialSearchResultDTO],
        target_attributes: Dict[str, Any],
        target_unit: Optional[str] = None,
        limit: int = 10,
    ) -> List[ScoredCandidateDTO]:
        if not candidates:
            return []

        compatible_candidates: List[tuple[MaterialSearchResultDTO, float]] = []
        for cand in candidates:
            if target_unit and not self._are_units_compatible(target_unit, cand.unidad):
                continue

            attr_score = self._compute_attribute_compatibility(target_attributes, cand.atributos or {})
            if target_attributes and attr_score == 0.0:
                continue
            compatible_candidates.append((cand, attr_score))

        # Si el filtro duro descartó todo, conservar los Top-10 candidatos con baja puntuación técnica
        if not compatible_candidates:
            compatible_candidates = [(c, 0.20) for c in candidates[:10]]

        # Limitar a Top-15 para BGE-Reranker (ahorro del 70% de cómputo frente a Top-50)
        shortlist = compatible_candidates[:15]
        candidate_texts = [
            f"{c.texto_breve} | {c.texto_largo}".strip(" |") if c.texto_largo else c.texto_breve
            for c, _ in shortlist
        ]
        rerank_scores = self.reranker_service.compute_scores(query=query, documents=candidate_texts)

        reranker_active = max(rerank_scores, default=0.0) > 0.0
        scored_results: List[ScoredCandidateDTO] = []

        for idx, (cand, attr_score) in enumerate(shortlist):
            r_score = rerank_scores[idx] if idx < len(rerank_scores) else 0.0
            if not reranker_active:
                final_score = 0.55 * cand.score_similitud + 0.45 * attr_score
            else:
                final_score = 0.45 * r_score + 0.35 * attr_score + 0.20 * cand.score_similitud

            scored_results.append(
                ScoredCandidateDTO(
                    material_id=cand.id,
                    codigo=cand.codigo,
                    texto_breve=cand.texto_breve,
                    texto_largo=cand.texto_largo or "",
                    unidad=cand.unidad,
                    semantic_score=round(cand.score_similitud, 4),
                    attribute_score=round(attr_score, 4),
                    rerank_score=round(r_score, 4),
                    final_score=round(final_score, 4),
                )
            )

        scored_results.sort(key=lambda item: item.final_score, reverse=True)
        return scored_results[:limit]

    @classmethod
    def _are_units_compatible(cls, u1: str, u2: str) -> bool:
        a = u1.upper().strip()
        b = u2.upper().strip()
        if a == b:
            return True
        for group in cls.UNIT_EQUIVALENCES.values():
            if a in group and b in group:
                return True
        return False

    @staticmethod
    def _normalize_attr_value(val: Any) -> str:
        return re.sub(r"\s+", " ", str(val).upper().strip())

    @classmethod
    def _compute_attribute_compatibility(cls, target: Dict[str, Any], candidate_attrs: Dict[str, Any]) -> float:
        if not target:
            return 1.0

        matches = 0
        conflicts = 0
        evaluated = 0

        for key, target_val in target.items():
            if key in candidate_attrs and candidate_attrs[key] is not None:
                evaluated += 1
                if cls._normalize_attr_value(candidate_attrs[key]) == cls._normalize_attr_value(target_val):
                    matches += 1
                else:
                    conflicts += 1

        if conflicts > 0:
            return 0.0
        if evaluated == 0:
            return 0.75
        return matches / evaluated