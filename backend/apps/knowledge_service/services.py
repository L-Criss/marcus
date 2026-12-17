# backend/apps/knowledge_service/services.py
import re
from typing import Dict, Any
from shared.exceptions import ValidationError
from .repositories import KnowledgeRepository
from .selectors import KnowledgeSelector

class KnowledgeService:
    def __init__(self, repository: KnowledgeRepository, selector: KnowledgeSelector):
        self.repository = repository
        self.selector = selector

    def normalize_units(self, text: str) -> str:
        """
        Normaliza dimensiones, unidades y abreviaturas técnicas de ingeniería.
        Combina reemplazos dinámicos de la BD con reglas estáticas en código.
        """
        if not text:
            return ""

        text = text.upper()

        # -------------------------------------------------------------
        # PASS 1: Sinónimos Dinámicos desde la Base de Datos (si existen)
        # -------------------------------------------------------------
        synonyms_map = self.selector.get_all_synonyms_mapping()
        for term, replacement in synonyms_map.items():
            pattern = r'\b' + re.escape(term.upper()) + r'\b'
            text = re.sub(pattern, replacement.upper(), text)

        # -------------------------------------------------------------
        # PASS 2: Reglas Estáticas de Ingeniería (Abreviaturas universales)
        # -------------------------------------------------------------
        
        # 1. Unidades de Medida y Dimensiones
        text = re.sub(r'(\d+)\s*"\s*', r'\1 INCH ', text)
        text = re.sub(r'(\d+)\s*IN\b', r'\1 INCH', text)
        
        # 2. Clases de Presión y Cédulas (Schedules)
        text = re.sub(r'\bCL(\d+)\b', r'CLASS \1', text)
        text = re.sub(r'\b(BORE|SCH)\s*(\d+)\b', r'SCHEDULE \2', text)

        # 3. Tipos de Conexión y Extremos (Sockets, Roscas, Biseles)
        text = re.sub(r'\bSW\b', r'SOCKETWELD', text)
        text = re.sub(r'\bBW\b', r'BUTTWELD', text)
        text = re.sub(r'\bNPT\b', r'THREADED NPT', text)
        text = re.sub(r'\bTHD\b', r'THREADED', text)

        # 4. Caras de Brida (Flanges)
        text = re.sub(r'\bRF\b', r'RAISED FACE', text)
        text = re.sub(r'\bFF\b', r'FLAT FACE', text)
        text = re.sub(r'\bRTJ\b', r'RING TYPE JOINT', text)

        # 5. Materiales Comunes
        text = re.sub(r'\bSS\s*(\d+)\b', r'STAINLESS STEEL \1', text)
        text = re.sub(r'\bCS\b', r'CARBON STEEL', text)
        text = re.sub(r'\bSS\b', r'STAINLESS STEEL', text)

        # Limpiar espacios dobles o sobrantes
        return re.sub(r'\s+', ' ', text).strip()

    def validate_attributes_against_schema(self, schema: Dict[str, Any], attributes: Dict[str, Any]) -> None:
        """Valida atributos solo si la categoría exige un esquema estricto."""
        if not schema:
            return

        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in attributes or attributes[field] is None:
                raise ValidationError(f"El atributo requerido '{field}' falta en el payload.")