# backend/ml_services/llm/qwen_service.py
import json
import logging
from typing import Any, Dict, Optional

from django.conf import settings

from ml_services.base_client import BaseMLHttpClient
from ml_services.registry import ModelRegistry
from shared.exceptions import InfrastructureError
from shared.interfaces import LLMServiceInterface

logger = logging.getLogger(__name__)


class QwenInferenceService(BaseMLHttpClient, LLMServiceInterface):
    """Adaptador HTTP para inferencia estructurada contra Ollama (Qwen)."""

    DEFAULT_SYSTEM_PROMPT = (
        "Eres un especialista en materiales industriales EPC. "
        "Responde únicamente con JSON válido que cumpla estrictamente el esquema indicado."
    )

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
        timeout: int = 120,
    ):
        registry = ModelRegistry()
        llm_cfg = registry.get_model_config("llm")
        self.base_url = (base_url or llm_cfg.endpoint).rstrip("/")
        self.model_name = model_name or llm_cfg.model_name
        self.last_meta: Dict[str, Any] = {}
        super().__init__(base_url=self.base_url, timeout=timeout)

    def generate_structured(
        self,
        prompt: str,
        response_schema: Dict[str, Any],
        system_prompt: Optional[str] = None,
        temperature: Optional[float] = None,
        num_predict: Optional[int] = None,
        num_ctx: Optional[int] = None,
    ) -> Dict[str, Any]:
        """
        Invoca Ollama /api/generate usando JSON Schema estricto en `format`.
        """
        payload: Dict[str, Any] = {
            "model": self.model_name,
            "prompt": prompt,
            "system": system_prompt or self.DEFAULT_SYSTEM_PROMPT,
            "stream": False,
            # Ollama >= 0.5 acepta un objeto JSON Schema directamente en `format`
            "format": response_schema if response_schema else "json",
            "keep_alive": getattr(settings, "OLLAMA_KEEP_ALIVE", "15m"),
            "options": {
                "temperature": (
                    temperature
                    if temperature is not None
                    else getattr(settings, "OLLAMA_TEMPERATURE", 0.0)
                ),
                "num_ctx": num_ctx or getattr(settings, "OLLAMA_NUM_CTX", 2048),
                "num_predict": num_predict or getattr(settings, "OLLAMA_NUM_PREDICT", 256),
            },
        }

        try:
            data = self._post("/api/generate", json=payload)
        except Exception as exc:
            logger.error("Error comunicando con Ollama (%s): %s", self.model_name, exc)
            raise InfrastructureError(f"Error de inferencia LLM ({self.model_name}): {exc}") from exc

        raw_response = (data.get("response") or "").strip()

        # Telemetría real de inferencia devuelta por Ollama
        eval_count = int(data.get("eval_count") or 0)
        prompt_eval_count = int(data.get("prompt_eval_count") or 0)
        eval_duration_ns = int(data.get("eval_duration") or 0)
        prompt_eval_duration_ns = int(data.get("prompt_eval_duration") or 0)
        tokens_per_sec = (
            round(eval_count / (eval_duration_ns / 1e9), 2)
            if eval_duration_ns > 0
            else 0.0
        )

        self.last_meta = {
            "model": self.model_name,
            "done_reason": data.get("done_reason"),
            "prompt_eval_count": prompt_eval_count,
            "eval_count": eval_count,
            "prompt_eval_ms": round(prompt_eval_duration_ns / 1e6, 2),
            "eval_ms": round(eval_duration_ns / 1e6, 2),
            "tokens_per_sec": tokens_per_sec,
        }

        if not raw_response:
            logger.warning("Respuesta vacía de Ollama. Meta: %s", self.last_meta)
            return {}

        return self._parse_json_strict(raw_response)

    def _parse_json_strict(self, raw_text: str) -> Dict[str, Any]:
        """Parsea JSON limpio tolerando únicamente bloques markdown ```json``` si ocurrieran."""
        cleaned = raw_text.strip()
        if cleaned.startswith("```"):
            lines = cleaned.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            cleaned = "\n".join(lines).strip()

        try:
            parsed = json.loads(cleaned)
            return parsed if isinstance(parsed, dict) else {"result": parsed}
        except json.JSONDecodeError as exc:
            logger.error(
                "JSON inválido desde Qwen (done_reason=%s): %s | preview=%s",
                self.last_meta.get("done_reason"),
                exc,
                cleaned[:300],
            )
            raise InfrastructureError(f"Salida JSON inválida del LLM: {exc}") from exc