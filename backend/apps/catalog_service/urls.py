# backend/apps/catalog_service/urls.py
from django.urls import path
from .api import (
    MaterialListCreateAPI,
    MaterialDetailUpdateAPI,
    BulkMaterialCreateAPI,
    EmbeddingStatusAPI,
    EmbeddingResumeAPI,
    CheckExistingCodesAPI,
)

urlpatterns = [
    path("check-existing/", CheckExistingCodesAPI.as_view(), name="material-check-existing"),
    path("materials/", MaterialListCreateAPI.as_view(), name="material-list-create"),
    path("materials/embeddings-status/", EmbeddingStatusAPI.as_view(), name="material-embeddings-status"),
    path("materials/embeddings-resume/", EmbeddingResumeAPI.as_view(), name="material-embeddings-resume"),
    path("materials/<int:material_id>/", MaterialDetailUpdateAPI.as_view(), name="material-detail-update"),
    path("materials/bulk/", BulkMaterialCreateAPI.as_view(), name="material-bulk-create"),
]