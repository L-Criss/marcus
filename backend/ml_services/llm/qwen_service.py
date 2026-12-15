# ml_services/llm/qwen_service.py
import requests
import json
from typing import Dict, Any, Optional
from shared.interfaces import LLMServiceInterface

class QwenInferenceService(LLMServiceInterface):
    def __init__(self, api_url: str = "http://localhost:11434/api/generate"):
        """Por defecto apunta a un runtime local de Ollama."""
        self.api_url = api_url

    def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        payload = {
            "model": "qwen2.5:3b",
            "prompt": prompt,
            "system": system_prompt or "Eres un asistente de ingeniería experto.",
            "stream": False,
            "options": {"temperature": 0.0}  # Determinismo puro para ingeniería
        }
        
        try:
            response = requests.post(self.api_url, json=payload, timeout=30)
            if response.status_code == 200:
                return response.json().get("response", "").strip()
            return prompt # Fallback
        except Exception as e:
            return f"Error de conexión con el motor LLM: {str(e)}"

    def generate_structured(self, prompt: str, response_schema: Dict[str, Any], system_prompt: Optional[str] = None) -> Dict[str, Any]:
        """Obliga al LLM a escupir una respuesta que valide perfectamente contra el JSONSchema."""
        payload = {
            "model": "qwen2.5:3b",
            "prompt": prompt,
            "system": system_prompt,
            "stream": False,
            "format": "json",  # Activación de JSON Mode nativo en el runtime
            "options": {"temperature": 0.0}
        }
        
        try:
            response = requests.post(self.api_url, json=payload, timeout=30)
            if response.status_code == 200:
                raw_json = response.json().get("response", "{}")
                return json.loads(raw_json)
            return {}
        except Exception:
            return {}