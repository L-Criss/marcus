# backend/apps/intelligence_service/urls.py
from django.urls import path
from .api import MaterialAnalysisAPI

app_name = "intelligence_service"

urlpatterns = [
    path("analyze/", MaterialAnalysisAPI.as_view(), name="material-analyze"),
]