# backend/apps/pricing_service/models.py
from django.db import models

class PurchaseHistory(models.Model):
    # Desacoplamiento lógico: apuntamos al ID de catálogo sin FK física
    material_id = models.IntegerField(db_index=True)
    proveedor = models.CharField(max_length=150)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default="USD")
    fecha = models.DateField()

    class Meta:
        db_table = "pricing_purchase_history"
        ordering = ["-fecha"]

    def __str__(self) -> str:
        return f"{self.proveedor} - {self.precio_unitario} {self.moneda}"