# backend/apps/catalog_service/api.py
from typing import Any
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from shared.exceptions import NotFoundError
from .dtos import MaterialCreateDTO, MaterialMasterUpdateDTO
from .factories import CatalogFactory
from .selectors import MaterialSelector
from django.core.cache import cache
from .models import Material, MaterialStatus
from .tasks import compute_missing_embeddings_async, EMBEDDING_JOB_LOCK_KEY


class MaterialListCreateAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = CatalogFactory.build_service()
        self.selector = MaterialSelector()

    def get(self, request) -> Response:
        query = request.query_params.get("q")
        categoria_id = request.query_params.get("categoria_id")
        estado = request.query_params.get("estado")
        limit = min(max(int(request.query_params.get("limit", 50)), 1), 200)
        offset = max(int(request.query_params.get("offset", 0)), 0)

        total, materials = self.selector.search_catalog(
            query=query,
            categoria_id=int(categoria_id) if categoria_id else None,
            estado=estado,
            limit=limit,
            offset=offset,
        )
        return Response(
            {
                "total": total,
                "limit": limit,
                "offset": offset,
                "results": [m.model_dump() for m in materials],
            },
            status=status.HTTP_200_OK,
        )

    def post(self, request) -> Response:
        try:
            dto = MaterialCreateDTO(**request.data)
            result = self.service.register_material(dto)
            return Response(result.model_dump(), status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class MaterialDetailUpdateAPI(APIView):
    """Permite consultar, enriquecer o activar materiales del maestro corporativo."""

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = CatalogFactory.build_service()
        self.selector = MaterialSelector()

    def get(self, request, material_id: int) -> Response:
        material = self.selector.get_by_id(material_id)
        if not material:
            return Response({"error": "Material no encontrado"}, status=status.HTTP_404_NOT_FOUND)
        return Response(material.model_dump(), status=status.HTTP_200_OK)

    def patch(self, request, material_id: int) -> Response:
        try:
            dto = MaterialMasterUpdateDTO(**request.data)
            updated = self.service.update_master_material(material_id, dto)
            return Response(updated.model_dump(), status=status.HTTP_200_OK)
        except NotFoundError as e:
            return Response({"error": e.message}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class BulkMaterialCreateAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = CatalogFactory.build_service()

    def post(self, request) -> Response:
        try:
            raw_items = request.data if isinstance(request.data, list) else request.data.get("materials", [])
            if not raw_items:
                return Response(
                    {"error": "Se requiere una lista de materiales en el payload"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            dtos = [MaterialCreateDTO(**item) for item in raw_items]
            # Guardar al instante en PostgreSQL sin esperar a tei_embeddings
            total_created = self.service.bulk_register_materials(dtos, compute_embeddings=False)

            if total_created > 0:
                compute_missing_embeddings_async.delay()

            return Response(
                {
                    "message": f"Se registraron {total_created} materiales. Embeddings en proceso en segundo plano.",
                    "total_created": total_created,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class EmbeddingStatusAPI(APIView):
    """Devuelve el progreso real de vectorización (embeddings) del catálogo maestro."""

    def get(self, request) -> Response:
        base_qs = Material.objects.exclude(estado=MaterialStatus.DEPRECATED)
        total = base_qs.count()
        pending = base_qs.filter(embedding__isnull=True).count()
        completed = total - pending
        is_running = bool(cache.get(EMBEDDING_JOB_LOCK_KEY))
        progress_pct = round((completed / total) * 100, 1) if total > 0 else 100.0

        return Response(
            {
                "total": total,
                "completed": completed,
                "pending": pending,
                "progress_pct": progress_pct,
                "is_running": is_running,
            },
            status=status.HTTP_200_OK,
        )
class EmbeddingResumeAPI(APIView):
    """Reanuda manualmente la generación de embeddings pendientes en Celery."""

    def post(self, request) -> Response:
        pending = (
            Material.objects.filter(embedding__isnull=True)
            .exclude(estado=MaterialStatus.DEPRECATED)
            .count()
        )
        if pending == 0:
            return Response(
                {"status": "completed", "message": "No hay embeddings pendientes."},
                status=status.HTTP_200_OK,
            )

        # Si el worker murió inesperadamente dejando el lock, permitir reanudar si no está activo
        cache.delete(EMBEDDING_JOB_LOCK_KEY)
        compute_missing_embeddings_async.delay()
        return Response(
            {
                "status": "queued",
                "pending": pending,
                "message": f"Se encoló el procesamiento de {pending} embedding(s) pendiente(s).",
            },
            status=status.HTTP_202_ACCEPTED,
        )


class CheckExistingCodesAPI(APIView):
    """Verifica qué códigos ya existen en el catálogo maestro antes de una carga masiva."""

    def post(self, request) -> Response:
        raw_codes = request.data.get("codes")
        if raw_codes is None:
            raw_codes = request.data.get("codigos", [])

        if not isinstance(raw_codes, list):
            return Response(
                {"error": "Se requiere una lista en 'codes' o 'codigos'."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        clean_codes = list(
            {
                str(c).upper().strip()
                for c in raw_codes
                if c is not None and str(c).strip()
            }
        )
        if not clean_codes:
            return Response(
                {"existing_codes": [], "total_checked": 0, "total_existing": 0},
                status=status.HTTP_200_OK,
            )

        existing = list(
            Material.objects.filter(codigo__in=clean_codes).values_list(
                "codigo", flat=True
            )
        )
        return Response(
            {
                "existing_codes": sorted(existing),
                "total_checked": len(clean_codes),
                "total_existing": len(existing),
            },
            status=status.HTTP_200_OK,
        )