# backend/apps/analytics_service/urls.py
from django.urls import path
from .api import GlobalDashboardAPI

app_name = "analytics_service"

urlpatterns = [
    path("dashboard/summary/", GlobalDashboardAPI.as_view(), name="global-summary"),
]