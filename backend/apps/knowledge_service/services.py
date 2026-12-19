# backend/apps/knowledge_service/services.py
import re
from typing import Dict, Any
from django.core.cache import cache
from shared.exceptions import ValidationError
from .repositories import KnowledgeRepository
from .selectors import KnowledgeSelector

SYNONYMS_CACHE_KEY = "marcus:knowledge:synonyms_map"
SYNONYMS_CACHE_TTL = 60 * 10  # 10 minutos


class KnowledgeService:
    def __init__(self, repository: KnowledgeRepository, selector: KnowledgeSelector):
        self.repository = repository
        self.selector = selector

    def get_synonyms_cached(self) -> Dict[str, str]:
        """Obtiene el diccionario de sinónimos desde Redis/memoria para evitar N+1 en BOM masivos."""
        try:
            cached = cache.get(SYNONYMS_CACHE_KEY)
            if cached is not None:
                return cached
        except Exception:
            pass

        mapping = self.selector.get_all_synonyms_mapping()
        try:
            cache.set(SYNONYMS_CACHE_KEY, mapping, timeout=SYNONYMS_CACHE_TTL)
        except Exception:
            pass
        return mapping

    def invalidate_synonyms_cache(self) -> None:
        try:
            cache.delete(SYNONYMS_CACHE_KEY)
        except Exception:
            pass

    def normalize_units(self, text: str) -> str:
        """
        Limpieza estructural mínima y genérica (no hardcodea normas específicas).
        Deja que BGE-M3 / Reranker / GLiNER resuelvan equivalencias semánticas.
        """
        if not text:
            return ""

        text = text.upper()

        # PASS 1: Sinónimos propios de la empresa/cliente desde BD (cacheados)
        synonyms_map = self.get_synonyms_cached()
        for term, replacement in synonyms_map.items():
            pattern = r"\b" + re.escape(term.upper()) + r"\b"
            text = re.sub(pattern, replacement.upper(), text)

        # PASS 2: Reglas estructurales genéricas para tokenización limpia en PostgreSQL
        # 1. Símbolos de pulgada (incluye fracciones como 3/4", 5/8", 1 1/2") y diámetro
        text = re.sub(r'(\d+(?:\s+\d+)?(?:/\d+)?)\s*"', r"\1 INCH ", text)
        text = re.sub(r"(\d+(?:\s+\d+)?(?:/\d+)?)\s*IN\b", r"\1 INCH", text)
        text = re.sub(r"\bPULG(?:ADA)?S?\b", "INCH", text)
        text = text.replace("Ø", " DIAMETRO ")

        # 2. Regla genérica para quitar guiones en códigos alfanuméricos (ej. A-106 -> A106, B-16.9 -> B16.9)
        text = re.sub(r"\b([A-Z]{1,4})-(\d)", r"\1\2", text)

        # 3. Abreviaturas universales de cédula y clase de presión
        text = re.sub(r"\bCL\s*(\d+)\b", r"CLASS \1", text)
        text = re.sub(r"\b(\d+)\s*(?:LB|LBS|#)\b", r"CLASS \1", text)
        text = re.sub(r"\bSCH\s*(\d+)\b", r"SCHEDULE \1", text)

        # 4. Limpiar puntuación redundante y espacios múltiples (conservando / y .)
        text = re.sub(r"[,;|]+", " ", text)
        return re.sub(r"\s+", " ", text).strip()

    def validate_attributes_against_schema(
        self, schema: Dict[str, Any], attributes: Dict[str, Any]
    ) -> None:
        """Valida atributos solo si la categoría exige un esquema estricto."""
        if not schema:
            return

        required_fields = schema.get("required", [])
        for field in required_fields:
            if field not in attributes or attributes[field] is None:
                raise ValidationError(
                    f"El atributo requerido '{field}' falta en el payload."
                )