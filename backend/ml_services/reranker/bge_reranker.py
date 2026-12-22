# backend/ml_services/reranker/bge_reranker.py
import logging
from typing import List, Optional
from django.conf import settings
from shared.interfaces import RerankerServiceInterface
from shared.exceptions import InfrastructureError
from ml_services.base_client import BaseMLHttpClient

logger = logging.getLogger(__name__)


class BGERerankerService(RerankerServiceInterface):
    def __init__(self, endpoint_url: Optional[str] = None):
        url = endpoint_url or getattr(settings, "BGE_RERANKER_API_URL", "http://localhost:8081/rerank")
        timeout = getattr(settings, "ML_BATCH_TIMEOUT_SECONDS", 45)
        self.client = BaseMLHttpClient(endpoint_url=url, default_timeout=timeout, max_retries=0)

    def compute_scores(self, query: str, documents: List[str]) -> List[float]:
        if not query or not documents:
            return []

        try:
            data = self.client.post_json({"query": query, "texts": documents})

            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], (int, float)):
                return [float(s) for s in data]

            if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                scores = [0.0] * len(documents)
                for item in data:
                    idx = item.get("index")
                    score = item.get("score", 0.0)
                    if idx is not None and 0 <= idx < len(scores):
                        scores[idx] = float(score)
                return scores

            if isinstance(data, dict):
                return [float(s) for s in data.get("scores", [0.0] * len(documents))]

            return [0.0] * len(documents)
        except InfrastructureError as exc:
            logger.warning("Fallback en BGE-Reranker: %s", exc.message)
            return [0.0] * len(documents)