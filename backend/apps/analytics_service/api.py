# backend/apps/analytics_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .selectors import AnalyticsSelector

class GlobalDashboardAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.selector = AnalyticsSelector()

    def get(self, request) -> Response:
        metrics = self.selector.get_global_dashboard_metrics()
        return Response(metrics, status=status.HTTP_200_OK)