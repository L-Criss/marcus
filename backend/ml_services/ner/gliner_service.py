# ml_services/ner/gliner_service.py
import requests
import logging
from typing import List, Dict, Any
from shared.interfaces import NERServiceInterface

logger = logging.getLogger(__name__)

class GLiNERRemoteService(NERServiceInterface):
    def __init__(self, endpoint_url: str = "http://localhost:8000/extract"):
        """Se conecta al microservicio independiente de extracción NER con GLiNER."""
        self.endpoint_url = endpoint_url

    def extract_entities(self, text: str, labels: List[str]) -> List[Dict[str, Any]]:
        """
        Envía el texto y las etiquetas dinámicas de la categoría industrial.
        
        Entrada:
            text = "VALVULA DE BOLA 2 INCH CLASS 150"
            labels = ["diametro", "presion"]
            
        Retorna:
            [{"text": "2 INCH", "label": "diametro"}, {"text": "CLASS 150", "label": "presion"}]
        """
        if not text or not text.strip() or not labels:
            return []
            
        payload = {
            "text": text.strip(),
            "labels": labels
        }
        
        try:
            response = requests.post(self.endpoint_url, json=payload, timeout=5)
            
            if response.status_code == 200:
                return response.json().get("entities", [])
            
            logger.error(f"Error en servicio GLiNER ({response.status_code}): {response.text}")
            return []

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout (5s) al contactar servicio GLiNER en {self.endpoint_url}. Continuando pipeline en fallback.")
            return []
            
        except requests.exceptions.RequestException as e:
            logger.warning(f"Error de conexión con microservicio GLiNER: {str(e)}. Fallback activo.")
            return []