# backend/ml_services/embeddings/bge_m3.py
import logging
from typing import List, Optional
from django.conf import settings
from shared.interfaces import EmbeddingServiceInterface
from shared.exceptions import InfrastructureError
from ml_services.base_client import BaseMLHttpClient

logger = logging.getLogger(__name__)


class BGEM3EmbeddingService(EmbeddingServiceInterface):
    def __init__(self, endpoint_url: Optional[str] = None):
        url = endpoint_url or getattr(settings, "BGE_M3_API_URL", "http://localhost:8080/embed")
        timeout = getattr(settings, "ML_HTTP_TIMEOUT_SECONDS", 10)
        self.client = BaseMLHttpClient(endpoint_url=url, default_timeout=timeout)

    def get_embedding(self, text: str, raise_on_error: bool = False) -> List[float]:
        if not text or not text.strip():
            return [0.0] * 1024
        try:
            data = self.client.post_json({"inputs": text.strip()})
            return data[0] if isinstance(data, list) and len(data) > 0 and isinstance(data[0], list) else data
        except InfrastructureError as exc:
            if raise_on_error:
                raise
            logger.error("Fallback embedding activado para texto '%s...': %s", text[:30], exc.message)
            return [0.01] * 1024

    def get_embeddings_batch(self, texts: List[str], raise_on_error: bool = False) -> List[List[float]]:
        if not texts:
            return []
        batch_timeout = getattr(settings, "ML_BATCH_TIMEOUT_SECONDS", 45)
        try:
            data = self.client.post_json({"inputs": [t.strip() for t in texts]}, timeout=batch_timeout)
            return data
        except InfrastructureError as exc:
            if raise_on_error:
                raise
            logger.error("Fallback batch embeddings activado (%d textos): %s", len(texts), exc.message)
            return [[0.01] * 1024 for _ in texts]