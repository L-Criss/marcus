# backend/apps/pricing_service/urls.py
from django.urls import path
from .api import MaterialPricingAPI, BatchMaterialPricingAPI, BulkPurchaseHistoryUploadAPI

app_name = "pricing_service"

urlpatterns = [
    path("materials/<int:material_id>/pricing/", MaterialPricingAPI.as_view(), name="material-pricing"),
    path("materials/batch/", BatchMaterialPricingAPI.as_view(), name="material-pricing-batch"),
    path("purchases/bulk/", BulkPurchaseHistoryUploadAPI.as_view(), name="purchases-bulk-upload"),
]