# backend/apps/pricing_service/dtos.py
from pydantic import BaseModel, Field
from decimal import Decimal
from datetime import date
from typing import Optional, List, Dict, Any


class PurchaseByCodeCreateDTO(BaseModel):
    codigo_material: str
    proveedor: str
    precio_unitario: Decimal = Field(..., gt=0)
    moneda: str = "USD"
    unidad_compra: str = "UND"
    fuente: str = "ERP"
    fecha: date


class BulkPurchaseUploadResultDTO(BaseModel):
    total_recibidos: int
    total_insertados: int
    codigos_no_encontrados: List[str] = Field(default_factory=list)


class FamilyReferenceRangeDTO(BaseModel):
    categoria_id: int
    precio_min_familia: Decimal
    precio_mediano_familia: Decimal
    precio_max_familia: Decimal
    total_muestras_familia: int


class PricingMetricsDTO(BaseModel):
    material_id: int
    estado_historial: str  # AVAILABLE_HIGH_CONFIDENCE | AVAILABLE_LOW_CONFIDENCE | NO_PURCHASE_HISTORY
    ultimo_precio: Optional[Decimal] = None
    precio_promedio: Optional[Decimal] = None
    precio_mediano: Optional[Decimal] = None
    precio_sugerido: Optional[Decimal] = None
    moneda: Optional[str] = None
    unidad_compra: Optional[str] = None
    fecha_ultima_compra: Optional[date] = None
    nivel_confianza: float = 0.0
    total_registros: int = 0
    referencia_familia: Optional[FamilyReferenceRangeDTO] = None
    detalle_economico: Dict[str, Any] = Field(default_factory=dict)