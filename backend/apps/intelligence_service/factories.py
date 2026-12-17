# backend/apps/intelligence_service/factories.py
from ml_services.llm.qwen_service import QwenInferenceService
from ml_services.embeddings.bge_m3 import BGEM3EmbeddingService
from ml_services.ner.gliner_service import GLiNERRemoteService
from ml_services.reranker.bge_reranker import BGERerankerService
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.catalog_service.selectors import MaterialSelector
from apps.pricing_service.services import PricingService
from apps.pricing_service.selectors import PricingSelector
from .services.intelligence_orchestrator import IntelligenceOrchestrator


class IntelligenceFactory:
    @staticmethod
    def build_orchestrator() -> IntelligenceOrchestrator:
        knowledge_service = KnowledgeService(
            repository=KnowledgeRepository(),
            selector=KnowledgeSelector(),
        )
        pricing_service = PricingService(selector=PricingSelector())
        return IntelligenceOrchestrator(
            llm_service=QwenInferenceService(),
            embedding_service=BGEM3EmbeddingService(),
            ner_service=GLiNERRemoteService(),
            reranker_service=BGERerankerService(),
            knowledge_service=knowledge_service,
            material_selector=MaterialSelector(),
            pricing_service=pricing_service,
        )