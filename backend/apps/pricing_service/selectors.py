# backend/apps/pricing_service/selectors.py
from django.db.models import Avg, StdDev
from typing import Optional, Dict, Any
import numpy as np
from .models import PurchaseHistory

class PricingSelector:
    def get_raw_metrics_for_material(self, material_id: int) -> Dict[str, Any]:
        """Extrae agregaciones clave de la base de datos para un material dado."""
        queryset = PurchaseHistory.objects.filter(material_id=material_id)
        
        if not queryset.exists():
            return {"total": 0}
            
        aggregates = queryset.aggregate(
            promedio=Avg("precio_unitario"),
            desviacion=StdDev("precio_unitario")
        )
        
        # Obtener los precios en una lista para calcular la mediana exacta vía numpy
        precios = list(queryset.values_list("precio_unitario", flat=True))
        ultimo_registro = queryset.first()

        return {
            "total": len(precios),
            "ultimo_precio": ultimo_registro.precio_unitario if ultimo_registro else None,
            "precio_promedio": aggregates["promedio"],
            "desviacion_estandar": aggregates["desviacion"] or 0.0,
            "precio_mediano": np.median(precios) if precios else None,
        }