# backend/apps/pricing_service/services.py
import math
from decimal import Decimal
from .selectors import PricingSelector
from .dtos import PricingMetricsDTO

class PricingService:
    def __init__(self, selector: PricingSelector):
        self.selector = selector

    def calculate_suggested_pricing(self, material_id: int) -> PricingMetricsDTO:
        data = self.selector.get_raw_metrics_for_material(material_id)
        
        if data["total"] == 0:
            return PricingMetricsDTO(material_id=material_id, nivel_confianza=0.0, total_registros=0)
            
        mu = float(data["precio_promedio"])
        sigma = float(data["desviacion_estandar"])
        n = data["total"]
        
        # Aplicación matemática de la fórmula de confianza
        coeficiente_variacion = (sigma / mu) if mu > 0 else 0.0
        factor_estabilidad = max(0.0, 1.0 - coeficiente_variacion)
        factor_volumen = 1.0 - math.exp(-0.2 * n)
        
        nivel_confianza = factor_estabilidad * factor_volumen
        
        # Regla de negocio: El precio sugerido mitiga distorsiones usando la mediana ponderada
        precio_sugerido = (Decimal(mu) + Decimal(data["precio_mediano"])) / 2

        return PricingMetricsDTO(
            material_id=material_id,
            ultimo_precio=data["ultimo_precio"],
            precio_promedio=data["precio_promedio"],
            precio_mediano=Decimal(data["precio_mediano"]),
            precio_sugerido=precio_sugerido,
            nivel_confianza=round(nivel_confianza, 2),
            total_registros=n
        )