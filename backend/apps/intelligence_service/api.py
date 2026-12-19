# backend/apps/intelligence_service/api.py
from typing import Any
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser, JSONParser
from rest_framework import status
from .dtos import PipelineInputDTO
from .factories import IntelligenceFactory
from .services.session_service import MatchingSessionService
from django.conf import settings
from .services.excel_parser import ExcelParserService
from .models import MatchingSession, SessionType, SessionStatus
from .tasks import process_bom_session_async
from django.db.models import Count
from apps.catalog_service.selectors import MaterialSelector


class MaterialAnalysisAPI(APIView):
    parser_classes = [JSONParser]

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        orchestrator = IntelligenceFactory.build_orchestrator()
        self.session_service = MatchingSessionService(orchestrator)

    def post(self, request) -> Response:
        try:
            raw_desc = request.data.get("raw_description") or request.data.get("query")
            limit = int(request.data.get("limit", 10))
            input_dto = PipelineInputDTO(raw_description=raw_desc, limit=limit)
            payload = self.session_service.process_single_and_persist(
                raw_description=input_dto.raw_description,
                limit=input_dto.limit,
            )
            return Response(payload, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BulkBOMMatchAPI(APIView):
    """Endpoint unificado (Opción B) para listas BOM en Excel (síncrono <=50 ítems, asíncrono >50)."""
    parser_classes = [MultiPartParser, FormParser]

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        orchestrator = IntelligenceFactory.build_orchestrator()
        self.session_service = MatchingSessionService(orchestrator)

    def post(self, request) -> Response:
        file_obj = request.FILES.get("file")
        if not file_obj:
            return Response(
                {"error": "Debe adjuntar un archivo Excel (.xlsx, .xls)"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            file_bytes = file_obj.read()
            parsed_items = ExcelParserService.parse_bom_file(file_bytes)
            threshold = getattr(settings, "BOM_ASYNC_THRESHOLD", 50)
            force_async = str(request.query_params.get("async", "false")).lower() == "true"

            if force_async or len(parsed_items) > threshold:
                session = MatchingSession.objects.create(
                    tipo=SessionType.BOM_EXCEL,
                    nombre_archivo=file_obj.name,
                    estado=SessionStatus.PROCESSING,
                )
                process_bom_session_async.delay(session.id, parsed_items)
                return Response(
                    {
                        "session_id": session.id,
                        "estado": SessionStatus.PROCESSING,
                        "filename": file_obj.name,
                        "total_items": len(parsed_items),
                        "detail": "Archivo BOM encolado para procesamiento asíncrono. Consulte /api/v1/intelligence/sessions/{session_id}/",
                    },
                    status=status.HTTP_202_ACCEPTED,
                )

            payload = self.session_service.process_bom_excel_and_persist(
                filename=file_obj.name,
                file_bytes=file_bytes,
            )
            return Response(payload, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class MatchingSessionDetailAPI(APIView):
    """Permite recuperar una sesión BOM persistida para revisión del especialista."""

    def get(self, request, session_id: int) -> Response:
        try:
            session = MatchingSession.objects.prefetch_related("items__candidates").get(id=session_id)
        except MatchingSession.DoesNotExist:
            return Response({"error": "Sesión no encontrada"}, status=status.HTTP_404_NOT_FOUND)

        all_candidate_ids = list(
            {
                c.material_id
                for item in session.items.all()
                for c in item.candidates.all()
            }
        )
        long_texts_map = MaterialSelector().get_long_texts_by_ids(all_candidate_ids)

        items_data = []
        for item in session.items.all():
            candidates = [
                {
                    "material_id": c.material_id,
                    "codigo": c.codigo_snapshot,
                    "texto_breve": c.texto_breve_snapshot,
                    "texto_largo": long_texts_map.get(c.material_id, ""),
                    "unidad": c.unidad_snapshot,
                    "ranking": c.ranking,
                    "semantic_score": c.score_semantico,
                    "attribute_score": c.score_tecnico,
                    "rerank_score": c.score_rerank,
                    "final_score": c.score_final,
                    "pricing_info": c.pricing_info,
                }
                for c in item.candidates.all()
            ]
            items_data.append(
                {
                    "matching_item_id": item.id,
                    "item_id": item.numero_linea,
                    "input_text": item.descripcion_original,
                    "normalized_text": item.descripcion_normalizada,
                    "cantidad": float(item.cantidad),
                    "categoria_identificada": item.categoria_inferida,
                    "atributos_extraidos": item.atributos_extraidos,
                    "estado_decision": item.estado_decision,
                    "material_seleccionado_id": item.material_seleccionado_id,
                    "candidates": candidates,
                }
            )

        return Response(
            {
                "session_id": session.id,
                "tipo": session.tipo,
                "filename": session.nombre_archivo,
                "estado": session.estado,
                "fecha_creacion": session.fecha_creacion,
                "items": items_data,
            },
            status=status.HTTP_200_OK,
        )


class MatchingSessionListAPI(APIView):
    """Lista las sesiones de matching individuales y BOM Excel para el historial en React."""

    def get(self, request) -> Response:
        tipo = request.query_params.get("tipo")
        estado = request.query_params.get("estado")
        limit = min(max(int(request.query_params.get("limit", 20)), 1), 100)
        offset = max(int(request.query_params.get("offset", 0)), 0)

        qs = MatchingSession.objects.annotate(total_items=Count("items"))
        if tipo:
            qs = qs.filter(tipo=tipo.upper())
        if estado:
            qs = qs.filter(estado=estado.upper())

        total = qs.count()
        results = [
            {
                "session_id": s.id,
                "tipo": s.tipo,
                "filename": s.nombre_archivo,
                "estado": s.estado,
                "error_detalle": s.error_detalle,
                "total_items": s.total_items,
                "fecha_creacion": s.fecha_creacion,
            }
            for s in qs[offset : offset + limit]
        ]
        return Response(
            {
                "total": total,
                "limit": limit,
                "offset": offset,
                "results": results,
            },
            status=status.HTTP_200_OK,
        )