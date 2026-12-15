# backend/apps/intelligence_service/api.py
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .dtos import PipelineInputDTO

from ml_services.llm.qwen_service import QwenInferenceService
from ml_services.embeddings.bge_m3 import BGEM3EmbeddingService
from ml_services.ner.gliner_service import GLiNERRemoteService
from shared.interfaces import LLMServiceInterface, EmbeddingServiceInterface, NERServiceInterface
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.catalog_service.selectors import MaterialSelector
from .services.intelligence_orchestrator import IntelligenceOrchestrator

class DummyLLMService(LLMServiceInterface):
    def generate(self, prompt, system_prompt=None): return "VALVULA BUTTERFLY STAINLESS STEEL 316 2 INCH CLASS 150"
    def generate_structured(self, prompt, response_schema, system_prompt=None): return {"diametro": "2 INCH", "rating": "CLASS 150", "material": "SS316"}

class DummyEmbeddingService(EmbeddingServiceInterface):
    def get_embedding(self, text): return [0.01] * 1024
    def get_embeddings_batch(self, texts): return [[0.01] * 1024]

class DummyNERService(NERServiceInterface):
    def extract_entities(self, text, labels): return []

class MaterialAnalysisAPI(APIView):
    def __init__(self, **kwargs):
        super().__init__(kwargs)

        # Instanciamos los motores reales que consumen los Runtimes de IA
        llm_engine = QwenInferenceService()
        embedding_engine = BGEM3EmbeddingService()
        ner_engine = GLiNERRemoteService()
        
        # Orquestación de dependencias del Monolito Modular en Memoria
        kn_service = KnowledgeService(KnowledgeRepository(), KnowledgeSelector())
        
        self.orchestrator = IntelligenceOrchestrator(
            llm_service=llm_engine,
            embedding_service=embedding_engine,
            ner_service=ner_engine,
            knowledge_service=kn_service,
            material_selector=MaterialSelector()
        )

    def post(self, request) -> Response:
        try:
            input_dto = PipelineInputDTO(**request.data)
            pipeline_result = self.orchestrator.process_bom_description(input_dto)
            return Response(pipeline_result.model_dump(), status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)