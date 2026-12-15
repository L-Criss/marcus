# backend/apps/catalog_service/tests.py
from django.test import TestCase
from shared.exceptions import ValidationError
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.dtos import CategoryCreateDTO

from .repositories import MaterialRepository
from .services import CatalogService
from .dtos import MaterialCreateDTO

class MaterialValidationTestCase(TestCase):
    def setUp(self):
        self.k_repo = KnowledgeRepository()
        self.k_sel = KnowledgeSelector()
        self.knowledge_service = KnowledgeService(self.k_repo, self.k_sel)
        self.catalog_service = CatalogService(MaterialRepository(), self.knowledge_service)

        # Crear categoría con esquema estricto de ingeniería
        self.category = self.k_repo.create_category(
            CategoryCreateDTO(
                nombre="válvula",
                schema_atributos={
                    "required": ["diametro", "rating"],
                    "properties": {"diametro": {"type": "string"}, "rating": {"type": "string"}}
                }
            )
        )

    def test_debe_fallar_si_faltan_atributos_requeridos(self):
        # Payload inválido: no incluye "rating"
        payload_invalido = MaterialCreateDTO(
            codigo="VLV-001",
            texto_breve="VALVULA INCOMPLETA",
            texto_largo="VALVULA SIN RATING",
            unidad="PC",
            categoria_id=self.category.id,
            atributos={"diametro": "2 INCH"},
            embedding=[0.1] * 1024
        )

        with self.assertRaises(ValidationError):
            self.catalog_service.register_material(payload_invalido)