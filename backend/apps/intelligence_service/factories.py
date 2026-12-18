# backend/apps/intelligence_service/factories.py
from ml_services.factory import MLServiceFactory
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
        ml_factory = MLServiceFactory()
        return IntelligenceOrchestrator(
            llm_service=ml_factory.build_llm_service(),
            embedding_service=ml_factory.build_embedding_service(),
            ner_service=ml_factory.build_ner_service(),
            reranker_service=ml_factory.build_reranker_service(),
            knowledge_service=knowledge_service,
            material_selector=MaterialSelector(),
            pricing_service=pricing_service,
        )