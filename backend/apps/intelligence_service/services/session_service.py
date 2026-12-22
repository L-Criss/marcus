# backend/apps/intelligence_service/services/session_service.py
from typing import List, Dict, Any, Optional
from django.db import transaction
from shared.exceptions import NotFoundError
from ..models import (
    MatchingSession,
    MatchingItem,
    MatchingCandidate,
    MatchingRunMetric,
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
    def process_single_and_persist(
        self,
        raw_description: str,
        limit: int = 10,
        strategy: str = "funnel_hybrid",
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
        rule_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        session = MatchingSession.objects.create(tipo=SessionType.SINGLE)
        result, telemetry = self.orchestrator.process_bom_description(
            PipelineInputDTO(raw_description=raw_description, limit=limit),
            strategy=strategy,
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
            rule_ids=rule_ids,
        )
       
        item_payload = self._persist_item_result(
            session=session,
            line_number=1,
            raw_text=raw_description,
            cantidad=1.0,
            result=result,
            telemetry=telemetry,
        )
        return {
            "session_id": session.id,
            "strategy": strategy,
            "consulta": result.consulta,
            "consulta_normalizada": result.consulta_normalizada,
            "categoria_identificada": result.categoria_identificada,
            "atributos_extraidos": result.atributos_extraidos,
            "estado_decision": item_payload["estado_decision"],
            "requiere_nuevo_codigo": item_payload["estado_decision"]
            == ItemDecisionStatus.NEW_CODE_REQUIRED,
            "telemetry": telemetry,
            "resultados": item_payload["candidatos"],
        }

    @transaction.atomic
    def process_bom_excel_and_persist(
        self,
        filename: str,
        file_bytes: bytes,
        strategy: str = "funnel_hybrid",
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
        rule_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        parsed_items = ExcelParserService.parse_bom_file(file_bytes)
        session = MatchingSession.objects.create(
            tipo=SessionType.BOM_EXCEL,
            nombre_archivo=filename,
            estado=SessionStatus.READY_FOR_REVIEW,
        )
        processed_items = self.populate_existing_session(
            session=session,
            parsed_items=parsed_items,
            strategy=strategy,
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
            rule_ids=rule_ids,
        )

        return {
            "session_id": session.id,
            "strategy": strategy,
            "estado": session.estado,
            "filename": filename,
            "total_processed": len(processed_items),
            "items": processed_items,
        }

    @transaction.atomic
    def populate_existing_session(
        self,
        session: MatchingSession,
        parsed_items: List[Dict[str, Any]],
        strategy: str = "funnel_hybrid",
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
        rule_ids: Optional[List[int]] = None,
    ) -> List[Dict[str, Any]]:
        processed_items = []
        for entry in parsed_items:
            result, telemetry = self.orchestrator.process_bom_description(
                PipelineInputDTO(raw_description=entry["raw_text"], limit=5),
                strategy=strategy,
                centro_filter=centro_filter,
                almacen_filter=almacen_filter,
                incluir_sin_almacen=incluir_sin_almacen,
                rule_ids=rule_ids,
            )
          
            item_payload = self._persist_item_result(
                session=session,
                line_number=entry["item_id"],
                raw_text=entry["raw_text"],
                cantidad=entry["cantidad"],
                result=result,
                telemetry=telemetry,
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
                    "requiere_nuevo_codigo": item_payload["estado_decision"]
                    == ItemDecisionStatus.NEW_CODE_REQUIRED,
                    "telemetry": telemetry,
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
        telemetry: Optional[Dict[str, Any]] = None,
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

        if telemetry:
            MatchingRunMetric.objects.create(
                session=session,
                item=item,
                strategy=telemetry.get("strategy", "funnel_hybrid"),
                model_profile=telemetry.get("model_profile", {}),
                context_signature=telemetry.get("context_signature", ""),
                total_latency_ms=telemetry.get("total_latency_ms", 0.0),
                stage_timings_ms=telemetry.get("stage_timings_ms", {}),
                ram_rss_mb=telemetry.get("ram_rss_mb", 0.0),
                ram_delta_mb=telemetry.get("ram_delta_mb", 0.0),
                cpu_percent=telemetry.get("cpu_percent", 0.0),
                cache_hit=bool(telemetry.get("cache_hit", False)),
                canonical_filter_used=bool(telemetry.get("canonical_filter_used", False)),
                canonical_fallback_used=bool(telemetry.get("canonical_fallback_used", False)),
                candidates_count=int(telemetry.get("candidates_count", len(result.resultados))),
            )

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
        try:
            item = MatchingItem.objects.get(id=matching_item_id)
        except MatchingItem.DoesNotExist as exc:
            raise NotFoundError(f"MatchingItem {matching_item_id} no encontrado.") from exc

        item.estado_decision = (
            ItemDecisionStatus.NEW_CODE_REQUIRED
            if is_new_code
            else ItemDecisionStatus.MATCHED
        )
        item.material_seleccionado_id = selected_material_id
        item.save(update_fields=["estado_decision", "material_seleccionado_id"])