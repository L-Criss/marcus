# backend/apps/pricing_service/dtos.py
from pydantic import BaseModel
from decimal import Decimal
from datetime import date
from typing import Optional

class PurchaseHistoryCreateDTO(BaseModel):
    material_id: int
    proveedor: str
    precio_unitario: Decimal
    moneda: str = "USD"
    fecha: date

class PricingMetricsDTO(BaseModel):
    material_id: int
    ultimo_precio: Optional[Decimal] = None
    precio_promedio: Optional[Decimal] = None
    precio_mediano: Optional[Decimal] = None
    precio_sugerido: Optional[Decimal] = None
    nivel_confianza: float  # De 0.0 a 1.0
    total_registros: int