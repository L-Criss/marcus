# backend/apps/pricing_service/tests.py
from django.test import TestCase
from decimal import Decimal
from datetime import date
from .models import PurchaseHistory
from .selectors import PricingSelector
from .services import PricingService

class PricingAlgorithmTestCase(TestCase):
    def setUp(self):
        self.selector = PricingSelector()
        self.service = PricingService(self.selector)
        
        # Escenario: Material con alta volatilidad de precios en el mercado (Baja confianza)
        self.material_volatil_id = 99
        PurchaseHistory.objects.create(material_id=self.material_volatil_id, proveedor="A", precio_unitario=Decimal("100.00"), fecha=date.today())
        PurchaseHistory.objects.create(material_id=self.material_volatil_id, proveedor="B", precio_unitario=Decimal("500.00"), fecha=date.today())
        PurchaseHistory.objects.create(material_id=self.material_volatil_id, proveedor="C", precio_unitario=Decimal("900.00"), fecha=date.today())

    def test_debe_calcular_baja_confianza_para_precios_volatiles(self):
        metrics = self.service.calculate_suggested_pricing(self.material_volatil_id)
        
        # Al haber una desviación estándar masiva en comparación al promedio, la confianza debe ser baja
        self.assertEqual(metrics.total_registros, 3)
        self.assertLess(metrics.nivel_confianza, 0.5)
        self.assertIsNotNone(metrics.precio_sugerido)