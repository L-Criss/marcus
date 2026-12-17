# backend/ml_services/llm/qwen_service.py
import json
import logging
from typing import Dict, Any, Optional
from django.conf import settings
from shared.interfaces import LLMServiceInterface
from shared.exceptions import InfrastructureError
from ml_services.base_client import BaseMLHttpClient

logger = logging.getLogger(__name__)


class QwenInferenceService(LLMServiceInterface):
    def __init__(self, api_url: Optional[str] = None, model_name: Optional[str] = None):
        url = api_url or getattr(settings, "OLLAMA_API_URL", "http://localhost:11434/api/generate")
        self.model_name = model_name or getattr(settings, "OLLAMA_MODEL_NAME", "qwen2.5:3b-industrial")
        timeout = getattr(settings, "ML_BATCH_TIMEOUT_SECONDS", 45)
        self.client = BaseMLHttpClient(endpoint_url=url, default_timeout=timeout)

    def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.0) -> str:
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt or "Eres un asistente de ingeniería experto.",
            "stream": False,
            "options": {"temperature": temperature},
        }
        try:
            data = self.client.post_json(payload)
            return data.get("response", "").strip()
        except InfrastructureError as exc:
            logger.warning("Fallback en Qwen generate: %s", exc.message)
            return prompt

    def generate_structured(
        self,
        prompt: str,
        response_schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt or "Responde estrictamente en JSON válido según el esquema solicitado.",
            "stream": False,
            "format": response_schema if isinstance(response_schema, dict) else "json",
            "options": {"temperature": 0.0},
        }
        try:
            data = self.client.post_json(payload)
            raw_json = data.get("response", "{}")
            return json.loads(raw_json) if isinstance(raw_json, str) else raw_json
        except (InfrastructureError, json.JSONDecodeError) as exc:
            logger.warning("Fallback en Qwen generate_structured: %s", str(exc))
            return {}