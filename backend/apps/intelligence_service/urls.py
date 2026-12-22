# backend/apps/intelligence_service/urls.py
from django.urls import path
from .api import (
    MaterialAnalysisAPI,
    BulkBOMMatchAPI,
    MatchingSessionListAPI,
    MatchingSessionDetailAPI,
    StrategyCompareAPI,
    MatchingMetricsSummaryAPI,
)

app_name = "intelligence_service"

urlpatterns = [
    path("analyze/", MaterialAnalysisAPI.as_view(), name="material-analyze"),
    path("single/", MaterialAnalysisAPI.as_view(), name="match-single"),
    path("compare/", StrategyCompareAPI.as_view(), name="strategy-compare"),
    path("metrics/", MatchingMetricsSummaryAPI.as_view(), name="metrics-summary"),
    path("bulk-excel/", BulkBOMMatchAPI.as_view(), name="match-bulk-excel"),
    path("sessions/", MatchingSessionListAPI.as_view(), name="session-list"),
    path("sessions/<int:session_id>/", MatchingSessionDetailAPI.as_view(), name="session-detail"),
]