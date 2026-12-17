# backend/apps/pricing_service/models.py
from django.db import models


class PricingSource(models.TextChoices):
    ERP = "ERP", "Orden de Compra ERP"
    QUOTATION = "COTIZACION", "Cotización de Proveedor"
    MANUAL = "MANUAL", "Registro Manual"


class PurchaseHistory(models.Model):
    # Desacoplamiento lógico: cardinalidad 0..N respecto a catalog_materials
    material_id = models.IntegerField(db_index=True)
    proveedor = models.CharField(max_length=150)
    precio_unitario = models.DecimalField(max_digits=12, decimal_places=2)
    moneda = models.CharField(max_length=3, default="USD")
    unidad_compra = models.CharField(max_length=20, default="UND")
    fuente = models.CharField(
        max_length=20,
        choices=PricingSource.choices,
        default=PricingSource.ERP,
    )
    fecha = models.DateField()

    class Meta:
        db_table = "pricing_purchase_history"
        ordering = ["-fecha"]
        indexes = [
            models.Index(fields=["material_id", "-fecha"], name="idx_pricing_mat_fecha"),
        ]

    def __str__(self) -> str:
        return f"[{self.material_id}] {self.proveedor} - {self.precio_unitario} {self.moneda}"