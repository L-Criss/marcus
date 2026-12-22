# backend/tests/fakes.py
import hashlib
from typing import List, Dict, Any, Optional
from shared.interfaces import (
    LLMServiceInterface,
    EmbeddingServiceInterface,
    NERServiceInterface,
    RerankerServiceInterface,
)


class FakeEmbeddingService(EmbeddingServiceInterface):
    def get_embedding(self, text: str) -> List[float]:
        # Genera un vector determinista de 1024d basado en el hash del texto
        digest = hashlib.sha256(text.upper().strip().encode("utf-8")).digest()
        base = [b / 255.0 for b in digest]
        return (base * 32)[:1024]

    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.get_embedding(t) for t in texts]


class FakeNERService(NERServiceInterface):
    def __init__(self, predefined: Optional[Dict[str, List[Dict[str, Any]]]] = None):
        self.predefined = predefined or {}

    def extract_entities(self, text: str, labels: List[str]) -> List[Dict[str, Any]]:
        return self.predefined.get(text, [])


class FakeRerankerService(RerankerServiceInterface):
    def __init__(self, simulate_down: bool = False):
        self.simulate_down = simulate_down

    def compute_scores(self, query: str, documents: List[str]) -> List[float]:
        if self.simulate_down:
            return [0.0] * len(documents)
        q_tokens = set(query.upper().split())
        scores = []
        for doc in documents:
            d_tokens = set(doc.upper().split())
            overlap = len(q_tokens & d_tokens) / max(len(q_tokens), 1)
            scores.append(round(overlap, 4))
        return scores


class FakeLLMService(LLMServiceInterface):
    def generate(self, prompt: str, system_prompt: Optional[str] = None, temperature: float = 0.0) -> str:
        return "RESPUESTA SIMULADA"

    def generate_structured(
        self, prompt: str, response_schema: Any, system_prompt: Optional[str] = None
    ) -> Dict[str, Any]:
        return {"category_name": "VALVULAS INDUSTRIALES", "suggested_attributes": ["diametro", "presion"]}