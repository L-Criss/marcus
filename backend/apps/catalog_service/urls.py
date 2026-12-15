# backend/apps/catalog_service/urls.py
from django.urls import path
from .api import MaterialCreateAPI, BulkMaterialCreateAPI

app_name = "catalog_service"

urlpatterns = [
    path("materials/", MaterialCreateAPI.as_view(), name="material-create"),
    path("materials/bulk/", BulkMaterialCreateAPI.as_view(), name="material-bulk-create"), # <-- NUEVO
]