# backend/apps/pricing_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .selectors import PricingSelector
from .services import PricingService

class MaterialPricingAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(kwargs)
        # Inyección limpia del selector en el servicio analítico
        self.service = PricingService(selector=PricingSelector())

    def get(self, request, material_id: int) -> Response:
        metrics = self.service.calculate_suggested_pricing(material_id)
        return Response(metrics.model_dump(), status=status.HTTP_200_OK)