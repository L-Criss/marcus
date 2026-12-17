# backend/apps/learning_service/api.py
from typing import Any
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .repositories import LearningRepository
from .selectors import LearningSelector
from .services import LearningService
from .dtos import FeedbackSubmitDTO, ApproveCategoryDTO


class UserFeedbackAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def post(self, request) -> Response:
        try:
            dto = FeedbackSubmitDTO(**request.data)
            result = self.service.record_specialist_decision(dto)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class TriggerDatasetCompilationAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def post(self, request) -> Response:
        version = request.data.get("version", "v1.0.0")
        try:
            summary = self.service.compile_reranker_dataset(version)
            return Response(summary.model_dump(), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class DiscoverCategoriesAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def get(self, request) -> Response:
        try:
            proposals = self.service.discover_unmapped_categories()
            return Response([p.model_dump() for p in proposals], status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


class ApproveCategoryProposalAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = LearningService(LearningRepository(), LearningSelector())

    def post(self, request) -> Response:
        try:
            dto = ApproveCategoryDTO(**request.data)
            result = self.service.approve_category_proposal(dto)
            return Response(result, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)