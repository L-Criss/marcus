# backend/apps/learning_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .repositories import LearningRepository
from .selectors import LearningSelector
from .services import LearningService
from .dtos import FeedbackSubmitDTO
from .dtos import ApproveCategoryDTO
from apps.catalog_service.models import Material
from apps.knowledge_service.models import Category # O el modelo correspondiente en tu knowledge_service

class UserFeedbackAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(kwargs)
        self.repository = LearningRepository()

    def post(self, request) -> Response:
        try:
            dto = FeedbackSubmitDTO(**request.data)
            feedback_record = self.repository.save_feedback(dto)
            return Response({"status": "Feedback registrado", "id": feedback_record.id}, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TriggerDatasetCompilationAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def post(self, request) -> Response:
        version = request.data.get("version", "v1.0.0")
        try:
            summary = self.service.compile_reranker_dataset(version)
            return Response(summary.model_dump(), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class DiscoverCategoriesAPI(APIView):
    """Llama a la capa de ML para descubrir patrones en materiales sin categoría."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def get(self, request) -> Response:
        try:
            proposals = self.service.discover_unmapped_categories()
            return Response([p.model_dump() for p in proposals], status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ApproveCategoryProposalAPI(APIView):
    """Registra la sugerencia validada en Knowledge y actualiza el Catálogo."""
    def post(self, request) -> Response:
        try:
            dto = ApproveCategoryDTO(**request.data)
            
            # 1. Crear categoría oficial en Knowledge Service
            nueva_cat = Category.objects.create(
                nombre=dto.suggested_name.upper().strip(),
                schema_atributos={"campos": dto.suggested_attributes}
            )

            # 2. Actualización masiva de los materiales en Catalog Service
            updated_count = Material.objects.filter(id__in=dto.material_ids).update(
                categoria_id=nueva_cat.id
            )

            return Response({
                "status": "Categoría aprobada e integrada",
                "categoria_id": nueva_cat.id,
                "materiales_actualizados": updated_count
            }, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)