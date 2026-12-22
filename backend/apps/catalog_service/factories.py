# backend/apps/catalog_service/factories.py
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from ml_services.factory import MLServiceFactory
from .repositories import MaterialRepository
from .services import CatalogService


class CatalogFactory:
    @staticmethod
    def build_service() -> CatalogService:
        knowledge_service = KnowledgeService(
            repository=KnowledgeRepository(),
            selector=KnowledgeSelector(),
        )
        ml_factory = MLServiceFactory()
        return CatalogService(
            repository=MaterialRepository(),
            knowledge_service=knowledge_service,
            embedding_service=ml_factory.build_embedding_service(),
        )