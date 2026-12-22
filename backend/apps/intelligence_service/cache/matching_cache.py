# backend/apps/intelligence_service/cache/matching_cache.py
import hashlib
import logging
from typing import List, Optional, Dict, Any
from django.core.cache import cache

logger = logging.getLogger(__name__)


class IntelligenceCache:
    EMBEDDING_TTL = 60 * 60 * 24 * 7  # 7 días
    MATCH_TTL = 60 * 60 * 6           # 6 horas
    VERSION_KEY = "marcus:catalog_cache_version"

    @staticmethod
    def _hash_text(normalized_text: str) -> str:
        return hashlib.sha256(normalized_text.strip().upper().encode("utf-8")).hexdigest()

    def _get_version(self) -> int:
        try:
            ver = cache.get(self.VERSION_KEY)
            if ver is None:
                cache.set(self.VERSION_KEY, 1, timeout=None)
                return 1
            return int(ver)
        except Exception:
            return 1

    def bump_version(self) -> None:
        """Invalida lógicamente todas las entradas de match ante cambios en el catálogo."""
        try:
            current = self._get_version()
            cache.set(self.VERSION_KEY, current + 1, timeout=None)
        except Exception as exc:
            logger.debug("Error incrementando versión de caché: %s", str(exc))

    def get_embedding(self, normalized_text: str) -> Optional[List[float]]:
        key = f"emb:{self._hash_text(normalized_text)}"
        try:
            return cache.get(key)
        except Exception as exc:
            logger.debug("Cache miss/error en get_embedding: %s", str(exc))
            return None

    def set_embedding(self, normalized_text: str, vector: List[float]) -> None:
        key = f"emb:{self._hash_text(normalized_text)}"
        try:
            cache.set(key, vector, timeout=self.EMBEDDING_TTL)
        except Exception as exc:
            logger.debug("Error guardando embedding en caché: %s", str(exc))

    
    def get_match_result(
        self,
        normalized_text: str,
        limit: int,
        context_signature: str = "default",
    ) -> Optional[Dict[str, Any]]:
        ver = self._get_version()
        key = (
            f"match:v{ver}:{context_signature}:"
            f"{limit}:{self._hash_text(normalized_text)}"
        )
        try:
            return cache.get(key)
        except Exception as exc:
            logger.debug("Cache miss/error en get_match_result: %s", str(exc))
            return None

    def set_match_result(
        self,
        normalized_text: str,
        limit: int,
        payload: Dict[str, Any],
        context_signature: str = "default",
    ) -> None:
        ver = self._get_version()
        key = (
            f"match:v{ver}:{context_signature}:"
            f"{limit}:{self._hash_text(normalized_text)}"
        )
        try:
            cache.set(key, payload, timeout=self.MATCH_TTL)
        except Exception as exc:
            logger.debug("Error guardando resultado en caché: %s", str(exc))
