# backend/ml_services/factory.py
from typing import Optional
from shared.interfaces import (
    EmbeddingServiceInterface,
    RerankerServiceInterface,
    NERServiceInterface,
    LLMServiceInterface,
)
from ml_services.registry import ModelRegistry
from ml_services.embeddings.bge_m3 import BGEM3EmbeddingService
from ml_services.reranker.bge_reranker import BGERerankerService
from ml_services.ner.gliner_service import GLiNERRemoteService
from ml_services.llm.qwen_service import QwenInferenceService


class MLServiceFactory:
    """Fábrica centralizada que instancia adaptadores según ai_models.yml."""

    def __init__(self, registry: Optional[ModelRegistry] = None):
        self.registry = registry or ModelRegistry()

    def build_embedding_service(self, model_key: Optional[str] = None) -> EmbeddingServiceInterface:
        spec = self.registry.get_model("embeddings", model_key)
        return BGEM3EmbeddingService(endpoint_url=spec.internal_url)

    def build_reranker_service(self, model_key: Optional[str] = None) -> RerankerServiceInterface:
        spec = self.registry.get_model("reranker", model_key)
        return BGERerankerService(endpoint_url=spec.internal_url)

    def build_ner_service(self, model_key: Optional[str] = None) -> NERServiceInterface:
        spec = self.registry.get_model("ner", model_key)
        return GLiNERRemoteService(endpoint_url=spec.internal_url)

    def build_llm_service(self, model_key: Optional[str] = None) -> LLMServiceInterface:
        spec = self.registry.get_model("llm", model_key)
        return QwenInferenceService(api_url=spec.internal_url, model_name=spec.model_id)