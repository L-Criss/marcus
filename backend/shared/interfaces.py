# backend/shared/interfaces.py
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional


class LLMServiceInterface(ABC):
    @abstractmethod
    def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.0) -> str:
        """Genera texto plano a partir de un prompt."""
        pass

    @abstractmethod
    def generate_structured(self, prompt: str, response_schema: Any, system_prompt: Optional[str] = None) -> Any:
        """Genera una respuesta estructurada validada usualmente por un esquema JSON/Pydantic."""
        pass


class EmbeddingServiceInterface(ABC):
    @abstractmethod
    def get_embedding(self, text: str) -> List[float]:
        """Genera un vector denso (1024 dims) a partir de un texto."""
        pass

    @abstractmethod
    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Genera un lote de embeddings de manera eficiente."""
        pass


class NERServiceInterface(ABC):
    @abstractmethod
    def extract_entities(self, text: str, labels: List[str]) -> List[Dict[str, Any]]:
        """Extrae entidades nombradas utilizando modelos como GLiNER."""
        pass


# AGREGADO: Contrato para el servicio de Re-ranking semántico
class RerankerServiceInterface(ABC):
    @abstractmethod
    def compute_scores(self, query: str, documents: List[str]) -> List[float]:
        """Calcula puntuaciones de relevancia entre una consulta y una lista de candidatos."""
        pass