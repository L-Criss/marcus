# backend/apps/pricing_service/repositories.py
from typing import List, Tuple
from .models import PurchaseHistory
from .dtos import PurchaseByCodeCreateDTO


class PricingRepository:
    def bulk_create_purchases(self, items: List[Tuple[int, PurchaseByCodeCreateDTO]]) -> int:
        """Inserta masivamente registros de compra ya resueltos a material_id."""
        records = [
            PurchaseHistory(
                material_id=material_id,
                proveedor=dto.proveedor.strip(),
                precio_unitario=dto.precio_unitario,
                moneda=dto.moneda.upper().strip(),
                unidad_compra=dto.unidad_compra.upper().strip(),
                fuente=dto.fuente.upper().strip(),
                fecha=dto.fecha,
            )
            for material_id, dto in items
        ]
        created = PurchaseHistory.objects.bulk_create(records, batch_size=500)
        return len(created)