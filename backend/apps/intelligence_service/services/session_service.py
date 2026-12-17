# backend/apps/intelligence_service/services/session_service.py
from typing import List, Dict, Any, Optional
from django.db import transaction
from shared.exceptions import NotFoundError
from ..models import (
    MatchingSession,
    MatchingItem,
    MatchingCandidate,
    SessionType,
    SessionStatus,
    ItemDecisionStatus,
)
from ..dtos import PipelineInputDTO
from .intelligence_orchestrator import IntelligenceOrchestrator
from .excel_parser import ExcelParserService


class MatchingSessionService:
    MIN_COMPATIBLE_SCORE = 0.72

    def __init__(self, orchestrator: IntelligenceOrchestrator):
        self.orchestrator = orchestrator

    @transaction.atomic
    def process_single_and_persist(self, raw_description: str, limit: int = 10) -> Dict[str, Any]:
        session = MatchingSession.objects.create(tipo=SessionType.SINGLE)
        result = self.orchestrator.process_bom_description(
            PipelineInputDTO(raw_description=raw_description, limit=limit)
        )
        item_payload = self._persist_item_result(
            session=session,
            line_number=1,
            raw_text=raw_description,
            cantidad=1.0,
            result=result,
        )
        return {
            "session_id": session.id,
            "consulta": result.consulta,
            "consulta_normalizada": result.consulta_normalizada,
            "categoria_identificada": result.categoria_identificada,
            "atributos_extraidos": result.atributos_extraidos,
            "estado_decision": item_payload["estado_decision"],
            "requiere_nuevo_codigo": item_payload["estado_decision"] == ItemDecisionStatus.NEW_CODE_REQUIRED,
            "resultados": item_payload["candidatos"],
        }

    @transaction.atomic
    def process_bom_excel_and_persist(self, filename: str, file_bytes: bytes) -> Dict[str, Any]:
        parsed_items = ExcelParserService.parse_bom_file(file_bytes)
        session = MatchingSession.objects.create(
            tipo=SessionType.BOM_EXCEL,
            nombre_archivo=filename,
            estado=SessionStatus.READY_FOR_REVIEW,
        )
        processed_items = self.populate_existing_session(session=session, parsed_items=parsed_items)
        return {
            "session_id": session.id,
            "estado": session.estado,
            "filename": filename,
            "total_processed": len(processed_items),
            "items": processed_items,
        }

    @transaction.atomic
    def populate_existing_session(
        self, session: MatchingSession, parsed_items: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        raw_descriptions = [entry["raw_text"] for entry in parsed_items]
        target_units = [entry.get("unidad") for entry in parsed_items]
        batch_results = self.orchestrator.process_bom_batch(
            raw_descriptions=raw_descriptions,
            target_units=target_units,
            limit=5,
        )

        processed_items = []
        for entry, result in zip(parsed_items, batch_results):
            item_payload = self._persist_item_result(
                session=session,
                line_number=entry["item_id"],
                raw_text=entry["raw_text"],
                cantidad=entry["cantidad"],
                result=result,
            )
            candidates = item_payload["candidatos"]
            processed_items.append(
                {
                    "matching_item_id": item_payload["matching_item_id"],
                    "item_id": entry["item_id"],
                    "input_text": entry["raw_text"],
                    "cantidad": entry["cantidad"],
                    "categoria_identificada": result.categoria_identificada,
                    "atributos_extraidos": result.atributos_extraidos,
                    "estado_decision": item_payload["estado_decision"],
                    "requiere_nuevo_codigo": item_payload["estado_decision"] == ItemDecisionStatus.NEW_CODE_REQUIRED,
                    "best_match": candidates[0] if candidates else None,
                    "other_candidates": candidates[1:] if len(candidates) > 1 else [],
                }
            )
        return processed_items

    def _persist_item_result(
        self,
        session: MatchingSession,
        line_number: int,
        raw_text: str,
        cantidad: float,
        result: Any,
    ) -> Dict[str, Any]:
        top_score = result.resultados[0].final_score if result.resultados else 0.0
        decision_status = (
            ItemDecisionStatus.PENDING
            if top_score >= self.MIN_COMPATIBLE_SCORE
            else ItemDecisionStatus.NEW_CODE_REQUIRED
        )

        item = MatchingItem.objects.create(
            session=session,
            numero_linea=line_number,
            descripcion_original=raw_text,
            descripcion_normalizada=result.consulta_normalizada,
            cantidad=cantidad,
            categoria_inferida=result.categoria_identificada,
            atributos_extraidos=result.atributos_extraidos,
            estado_decision=decision_status,
        )

        candidate_models = [
            MatchingCandidate(
                item=item,
                material_id=idx_cand.material_id,
                codigo_snapshot=idx_cand.codigo,
                texto_breve_snapshot=idx_cand.texto_breve,
                unidad_snapshot=idx_cand.unidad,
                ranking=rank,
                score_semantico=idx_cand.semantic_score,
                score_tecnico=idx_cand.attribute_score,
                score_rerank=idx_cand.rerank_score,
                score_final=idx_cand.final_score,
                pricing_info=idx_cand.pricing_info,
            )
            for rank, idx_cand in enumerate(result.resultados, start=1)
        ]
        MatchingCandidate.objects.bulk_create(candidate_models)

        return {
            "matching_item_id": item.id,
            "estado_decision": decision_status,
            "candidatos": [c.model_dump() for c in result.resultados],
        }

    @staticmethod
    def mark_item_decision(
        matching_item_id: int,
        selected_material_id: Optional[int],
        is_new_code: bool = False,
    ) -> None:
        """Contrato de aplicación para que learning_service actualice el estado del ítem BOM."""
        try:
            item = MatchingItem.objects.get(id=matching_item_id)
        except MatchingItem.DoesNotExist as exc:
            raise NotFoundError(f"MatchingItem {matching_item_id} no encontrado.") from exc

        if is_new_code:
            item.estado_decision = ItemDecisionStatus.NEW_CODE_REQUIRED
            item.material_seleccionado_id = selected_material_id
        else:
            item.estado_decision = ItemDecisionStatus.MATCHED
            item.material_seleccionado_id = selected_material_id
        item.save(update_fields=["estado_decision", "material_seleccionado_id"])