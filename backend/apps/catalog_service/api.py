# backend/apps/catalog_service/api.py
from typing import Any
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from shared.exceptions import NotFoundError
from .dtos import MaterialCreateDTO, MaterialMasterUpdateDTO
from .factories import CatalogFactory
from .selectors import MaterialSelector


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
            total_created = self.service.bulk_register_materials(dtos)

            return Response(
                {
                    "message": f"Se registraron exitosamente {total_created} materiales.",
                    "total_created": total_created,
                },
                status=status.HTTP_201_CREATED,
            )
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)