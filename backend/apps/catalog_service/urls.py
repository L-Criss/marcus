# backend/apps/catalog_service/urls.py
from django.urls import path
from .api import MaterialListCreateAPI, MaterialDetailUpdateAPI, BulkMaterialCreateAPI

app_name = "catalog_service"

urlpatterns = [
    path("materials/", MaterialListCreateAPI.as_view(), name="material-list-create"),
    path("materials/<int:material_id>/", MaterialDetailUpdateAPI.as_view(), name="material-detail-update"),
    path("materials/bulk/", BulkMaterialCreateAPI.as_view(), name="material-bulk-create"),
]