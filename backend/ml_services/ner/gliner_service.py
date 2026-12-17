# backend/ml_services/ner/gliner_service.py
import logging
from typing import List, Dict, Any, Optional
from django.conf import settings
from shared.interfaces import NERServiceInterface
from shared.exceptions import InfrastructureError
from ml_services.base_client import BaseMLHttpClient

logger = logging.getLogger(__name__)


class GLiNERRemoteService(NERServiceInterface):
    def __init__(self, endpoint_url: Optional[str] = None):
        url = endpoint_url or getattr(settings, "GLINER_API_URL", "http://localhost:8082/extract")
        timeout = getattr(settings, "ML_HTTP_TIMEOUT_SECONDS", 10)
        self.client = BaseMLHttpClient(endpoint_url=url, default_timeout=timeout)

    def extract_entities(self, text: str, labels: List[str]) -> List[Dict[str, Any]]:
        if not text or not text.strip() or not labels:
            return []

        try:
            data = self.client.post_json({"text": text.strip(), "labels": labels})
            return data.get("entities", []) if isinstance(data, dict) else []
        except InfrastructureError as exc:
            logger.warning("Fallback en GLiNER: %s", exc.message)
            return []