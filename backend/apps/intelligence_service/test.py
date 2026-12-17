# backend/apps/intelligence_service/tests.py
from django.test import TestCase
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.dtos import CategoryCreateDTO
from apps.catalog_service.repositories import MaterialRepository
from apps.catalog_service.selectors import MaterialSelector
from apps.catalog_service.dtos import MaterialCreateDTO

from .dtos import PipelineInputDTO
from .services.intelligence_orchestrator import IntelligenceOrchestrator
from .api import DummyLLMService, DummyEmbeddingService, DummyNERService

class AIPipelineTestCase(TestCase):
    def setUp(self):
        # 1. Configurar base de conocimiento
        self.k_repo = KnowledgeRepository()
        self.k_sel = KnowledgeSelector()
        self.k_service = KnowledgeService(self.k_repo, self.k_sel)
        
        self.category = self.k_repo.create_category(
            CategoryCreateDTO(
                nombre="válvula",
                schema_atributos={"required": [], "properties": {"diametro": {"type": "string"}}}
            )
        )
        
        # 2. Registrar un material real en catálogo con su embedding indexado
        self.cat_repo = MaterialRepository()
        self.cat_selector = MaterialSelector()
        self.cat_repo.create(
            MaterialCreateDTO(
                codigo="MAT-VLV-01",
                texto_breve="VALVULA BUTTERFLY TEST",
                texto_largo="VALVULA DE PRUEBA INTEGRAL",
                unidad="PC",
                categoria_id=self.category.id,
                atributos={"diametro": "2 INCH"},
                embedding=[0.01] * 1024
            )
        )
        
        # 3. Instanciar orquestador de Inteligencia
        self.orchestrator = IntelligenceOrchestrator(
            llm_service=DummyLLMService(),
            embedding_service=DummyEmbeddingService(),
            ner_service=DummyNERService(),
            knowledge_service=self.k_service,
            material_selector=self.cat_selector
        )

    def test_pipeline_ejecucion_flujo_completo(self):
        input_data = PipelineInputDTO(raw_description="VALV BF SS316 2 CL150")
        
        response = self.orchestrator.process_bom_description(input_data)
        
        self.assertEqual(response.categoria_identificada, "válvula")
        self.assertTrue(len(response.resultados) > 0)
        self.assertEqual(response.resultados[0].codigo, "MAT-VLV-01")
        self.assertGreater(response.resultados[0].final_score, 0.0)