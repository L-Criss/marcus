# backend/apps/intelligence_service/strategies/qwen_direct.py
import logging
from typing import Any, Dict, List, Optional

from apps.catalog_service.selectors import MaterialSelector
from apps.intelligence_service.dtos import MatchCandidateDTO
from shared.interfaces import LLMServiceInterface

logger = logging.getLogger(__name__)

QWEN_RANKING_SCHEMA: Dict[str, Any] = {
    "type": "object",
    "properties": {
        "ranked_matches": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "material_id": {"type": "integer"},
                    "score": {"type": "number"},
                },
                "required": ["material_id", "score"],
            },
        }
    },
    "required": ["ranked_matches"],
}


class QwenDirectMatchStrategy:
    """
    Estrategia B1: Recuperación léxica ligera en PostgreSQL + Ranking estructurado con Qwen.
    100% independiente de BGE-M3, BGE-Reranker y GLiNER.
    """

    def __init__(
        self,
        llm_service: LLMServiceInterface,
        material_selector: Optional[MaterialSelector] = None,
    ):
        self.llm_service = llm_service
        self.material_selector = material_selector or MaterialSelector()

    def execute(
        self,
        raw_description: str,
        normalized_text: str,
        limit: int = 5,
        pool_size: int = 12,
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
        canonical_filters: Optional[Dict[str, str]] = None,
        business_rules_summary: str = "",
    ) -> Dict[str, Any]:
        candidates = self.material_selector.retrieve_candidates_for_llm(
            normalized_text=normalized_text,
            limit=max(pool_size, limit),
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
            canonical_filters=canonical_filters,
        )

        if not candidates:
            return {
                "candidates": [],
                "retrieved_count": 0,
                "llm_meta": {},
            }

        candidates_by_id = {m.id: m for m in candidates}
        candidates_lines = [
            f"{m.id} | {m.codigo} | {m.descripcion_corta or m.descripcion_larga}"
            for m in candidates
        ]

        rules_block = f"\nReglas activas: {business_rules_summary}" if business_rules_summary else ""
        prompt = (
            f"Consulta BOM: {raw_description}\n"
            f"Normalizada: {normalized_text}{rules_block}\n\n"
            f"Candidatos (ID | CODIGO | DESCRIPCION):\n"
            + "\n".join(candidates_lines)
            + f"\n\nEvalúa equivalencia técnica (tipo, dimensiones, presión/rating, material, norma). "
            f"Devuelve máximo {limit} candidatos ordenados de mayor a menor compatibilidad "
            f"con score entre 0.0 y 1.0. Usa únicamente IDs de la lista."
        )

        llm_output = self.llm_service.generate_structured(
            prompt=prompt,
            response_schema=QWEN_RANKING_SCHEMA,
        )
        llm_meta = getattr(self.llm_service, "last_meta", {}) or {}

        ranked_raw = llm_output.get("ranked_matches", []) if isinstance(llm_output, dict) else []
        results: List[MatchCandidateDTO] = []
        seen_ids = set()

        for item in ranked_raw:
            if not isinstance(item, dict):
                continue
            mat_id = item.get("material_id")
            if mat_id not in candidates_by_id or mat_id in seen_ids:
                continue

            seen_ids.add(mat_id)
            raw_score = float(item.get("score", 0.0))
            clamped_score = max(0.0, min(1.0, round(raw_score, 4)))
            mat = candidates_by_id[mat_id]

            results.append(
                MatchCandidateDTO(
                    material_id=mat.id,
                    codigo=mat.codigo,
                    descripcion_corta=mat.descripcion_corta,
                    descripcion_larga=mat.descripcion_larga,
                    unidad_medida=mat.unidad_medida,
                    score_similitud=clamped_score,
                    score_final=clamped_score,
                    atributos=mat.atributos or {},
                )
            )
            if len(results) >= limit:
                break

        return {
            "candidates": results,
            "retrieved_count": len(candidates),
            "llm_meta": llm_meta,
        }