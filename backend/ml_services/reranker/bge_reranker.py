# ml_services/reranker/bge_reranker.py
import requests
import logging
from typing import List, Dict, Any
from shared.interfaces import RerankerServiceInterface

logger = logging.getLogger(__name__)

class BGERerankerService(RerankerServiceInterface):
    def __init__(self, endpoint_url: str = "http://localhost:8081/rerank"):
        """Se conecta al contenedor de inferencia de BGE-Reranker (puerto 8081)."""
        self.endpoint_url = endpoint_url

    def compute_scores(self, query: str, documents: List[str]) -> List[float]:
        """
        Envía la query y una lista de textos de materiales candidatos.
        Retorna una lista de scores de relevancia puros alineados con la lista de documentos.
        """
        if not query or not documents:
            return []
            
        payload = {
            "query": query,
            "texts": documents  # "texts" es el nombre estándar en TEI e Infinity
        }
        
        try:
            response = requests.post(self.endpoint_url, json=payload, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                
                # Caso A: El servidor retorna lista directa de floats [0.95, 0.12, ...]
                if isinstance(data, list) and len(data) > 0 and isinstance(data[0], (int, float)):
                    return data

                # Caso B: Formato HuggingFace TEI/Infinity -> [{"index": 0, "score": 0.95}, ...]
                if isinstance(data, list) and len(data) > 0 and isinstance(data[0], dict):
                    # Ordenar la respuesta para asegurar correspondencia exacta con el orden original
                    scores = [0.0] * len(documents)
                    for item in data:
                        idx = item.get("index")
                        score = item.get("score", 0.0)
                        if idx is not None and idx < len(scores):
                            scores[idx] = score
                    return scores

                # Caso C: Respuesta en clave de diccionario {"scores": [0.95, ...]}
                if isinstance(data, dict):
                    return data.get("scores", [0.0] * len(documents))

            logger.error(f"Error en servicio Reranker ({response.status_code}): {response.text}")
            return [0.0] * len(documents)

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout al contactar servicio Reranker ({self.endpoint_url}). Asignando scores en 0.")
            return [0.0] * len(documents)
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error de conexión con Reranker: {str(e)}. Fallback activo.")
            return [0.0] * len(documents)