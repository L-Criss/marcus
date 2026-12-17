# backend/apps/knowledge_service/api.py
from typing import Any
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .repositories import KnowledgeRepository
from .selectors import KnowledgeSelector
from .dtos import CategoryCreateDTO


class CategoryListCreateAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.repository = KnowledgeRepository()
        self.selector = KnowledgeSelector()

    def get(self, request) -> Response:
        categories = self.selector.list_all_categories()
        return Response(
            [c.model_dump(exclude={"centroid_embedding"}) for c in categories],
            status=status.HTTP_200_OK,
        )
        
    def post(self, request) -> Response:
        try:
            dto = CategoryCreateDTO(**request.data)
            result = self.repository.create_category(dto)
            return Response(result.model_dump(), status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class SynonymCreateAPI(APIView):
    """Endpoint para listar y registrar términos equivalentes o modismos técnicos."""
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.repository = KnowledgeRepository()
        self.selector = KnowledgeSelector()

    def get(self, request) -> Response:
        mapping = self.selector.get_all_synonyms_mapping()
        payload = [
            {"termino": termino, "equivalente": equivalente}
            for termino, equivalente in sorted(mapping.items())
        ]
        return Response(payload, status=status.HTTP_200_OK)

    def post(self, request) -> Response:
        termino = request.data.get("termino")
        equivalente = request.data.get("equivalente")

        if not termino or not equivalente:
            return Response(
                {"error": "Los campos 'termino' y 'equivalente' son requeridos."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        synonym = self.repository.create_synonym(termino, equivalente)
        return Response(
            {
                "id": synonym.id,
                "termino": synonym.termino,
                "equivalente": synonym.equivalente,
            },
            status=status.HTTP_201_CREATED,
        )