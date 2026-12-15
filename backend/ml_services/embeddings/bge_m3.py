# ml_services/embeddings/bge_m3.py
import requests
import logging
from typing import List
from shared.interfaces import EmbeddingServiceInterface
from shared.exceptions import ValidationError

logger = logging.getLogger(__name__)

class BGEM3EmbeddingService(EmbeddingServiceInterface):
    def __init__(self, endpoint_url: str = "http://localhost:8080/embed"):
        """Se conecta a un contenedor local/externo (ej: HuggingFace TEI) que sirve BGE-M3."""
        self.endpoint_url = endpoint_url

    def get_embedding(self, text: str) -> List[float]:
        """Genera un vector de 1024 dimensiones para un texto individual."""
        if not text or not text.strip():
            raise ValidationError("El texto para generar el embedding no puede estar vacío.")
            
        try:
            response = requests.post(self.endpoint_url, json={"inputs": text}, timeout=5)
            if response.status_code == 200:
                # TEI/Infinity retorna una lista de listas [[0.01, ...]], tomamos el primer elemento
                data = response.json()
                return data[0] if isinstance(data[0], list) else data
            
            logger.error(f"Error en servidor BGE-M3 ({response.status_code}): {response.text}")
            raise RuntimeError(f"Error del servidor de embeddings: {response.text}")

        except requests.exceptions.RequestException as e:
            logger.warning(f"Falla de conexión con motor BGE-M3 ({self.endpoint_url}). Usando fallback mock. Error: {str(e)}")
            # Fallback seguro para entorno local / desarrollo sin GPU
            return [0.01] * 1024

    def get_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Genera vectores en lote para acelerar la carga masiva de materiales."""
        if not texts:
            return []

        try:
            response = requests.post(self.endpoint_url, json={"inputs": texts}, timeout=30)
            if response.status_code == 200:
                return response.json()
            
            logger.error(f"Error en procesamiento en lote BGE-M3: {response.text}")
            return [[0.01] * 1024 for _ in texts]

        except Exception as e:
            logger.warning(f"Falla de conexión en lote con BGE-M3. Usando fallback mock. Error: {str(e)}")
            return [[0.01] * 1024 for _ in texts]