# backend/apps/pricing_service/urls.py
from django.urls import path
from .api import MaterialPricingAPI

app_name = "pricing_service"

urlpatterns = [
    path("materials/<int:material_id>/pricing/", MaterialPricingAPI.as_view(), name="material-pricing"),
]