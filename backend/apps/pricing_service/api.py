# backend/apps/pricing_service/api.py
from io import BytesIO
from typing import Any, List
import pandas as pd
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
from rest_framework import status
from .selectors import PricingSelector
from .services import PricingService
from .dtos import PurchaseByCodeCreateDTO


class MaterialPricingAPI(APIView):
    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = PricingService(selector=PricingSelector())

    def get(self, request, material_id: int) -> Response:
        metrics = self.service.calculate_suggested_pricing(material_id)
        return Response(metrics.model_dump(mode="json"), status=status.HTTP_200_OK)


class BatchMaterialPricingAPI(APIView):
    """Consulta en lote de métricas económicas para múltiples materiales."""
    parser_classes = [JSONParser]

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = PricingService(selector=PricingSelector())

    def post(self, request) -> Response:
        material_ids = request.data.get("material_ids", [])
        if not isinstance(material_ids, list):
            return Response({"error": "'material_ids' debe ser una lista de enteros."}, status=status.HTTP_400_BAD_REQUEST)

        metrics_map = self.service.calculate_suggested_pricing_batch([int(mid) for mid in material_ids])
        return Response(
            {str(mid): dto.model_dump(mode="json") for mid, dto in metrics_map.items()},
            status=status.HTTP_200_OK,
        )


class BulkPurchaseHistoryUploadAPI(APIView):
    """
    Permite ingestar el historial de compras externo (ERP) vinculado por código de material.
    Acepta payload JSON {"purchases": [...]} o archivo Excel/CSV multipart ('file').
    """
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def __init__(self, **kwargs: Any):
        super().__init__(**kwargs)
        self.service = PricingService(selector=PricingSelector())

    def post(self, request) -> Response:
        try:
            dtos: List[PurchaseByCodeCreateDTO] = []

            if "file" in request.FILES:
                file_obj = request.FILES["file"]
                raw_bytes = file_obj.read()
                df = (
                    pd.read_csv(BytesIO(raw_bytes))
                    if file_obj.name.lower().endswith(".csv")
                    else pd.read_excel(BytesIO(raw_bytes))
                )
                df.columns = [str(c).strip().lower() for c in df.columns]
                for _, row in df.iterrows():
                    if pd.isna(row.get("codigo_material")) or pd.isna(row.get("precio_unitario")):
                        continue
                    dtos.append(
                        PurchaseByCodeCreateDTO(
                            codigo_material=str(row["codigo_material"]).strip(),
                            proveedor=str(row.get("proveedor", "NO ESPECIFICADO")).strip(),
                            precio_unitario=row["precio_unitario"],
                            moneda=str(row.get("moneda", "USD")).strip(),
                            unidad_compra=str(row.get("unidad_compra", "UND")).strip(),
                            fuente=str(row.get("fuente", "ERP")).strip(),
                            fecha=pd.to_datetime(row["fecha"]).date(),
                        )
                    )
            else:
                raw_list = request.data if isinstance(request.data, list) else request.data.get("purchases", [])
                dtos = [PurchaseByCodeCreateDTO(**item) for item in raw_list]

            if not dtos:
                return Response(
                    {"error": "No se encontraron registros válidos de compras para procesar."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            summary = self.service.ingest_purchases_by_code(dtos)
            return Response(summary.model_dump(mode="json"), status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)