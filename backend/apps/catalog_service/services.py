# backend/apps/catalog_service/services.py
import logging
import re
import uuid
from typing import List, Optional, Dict, Any
from django.core.cache import cache
from shared.exceptions import ValidationError, NotFoundError, InfrastructureError
from shared.interfaces import EmbeddingServiceInterface
from .dtos import MaterialCreateDTO, MaterialDTO, MaterialMasterUpdateDTO
from .repositories import MaterialRepository
from .models import MaterialStatus

logger = logging.getLogger(__name__)
CATALOG_CACHE_VERSION_KEY = "marcus:catalog_cache_version"
EMBEDDING_BATCH_SIZE = 16


def _clean_texto_largo(texto_largo: Optional[str]) -> str:
    """Elimina el prefijo redundante 'Texto corto: ... Texto largo:' si proviene de SAP/ERP."""
    if not texto_largo:
        return ""
    match = re.search(r"texto\s+largo\s*:\s*([\s\S]+)", texto_largo, re.IGNORECASE)
    return (match.group(1) if match else texto_largo).strip()


def _build_embedding_text(
    texto_breve_normalizado: str,
    texto_largo: Optional[str] = "",
    atributos: Optional[Dict[str, Any]] = None,
    canonical_keys: Optional[List[str]] = None,
) -> str:
    """Construye el texto enriquecido para embeddings incluyendo atributos canónicos configurados."""
    partes: List[str] = []
    if atributos and canonical_keys:
        for key in canonical_keys:
            val = str(atributos.get(f"{key}_canon") or atributos.get(key) or "").strip()
            if val:
                partes.append(f"{key.upper()}: {val}")
    if texto_breve_normalizado and texto_breve_normalizado.strip():
        partes.append(texto_breve_normalizado.strip())
    largo_limpio = _clean_texto_largo(texto_largo)
    if largo_limpio:
        partes.append(largo_limpio)
    return " | ".join(partes)


class CatalogService:
    def __init__(
        self,
        repository: MaterialRepository,
        knowledge_service=None,
        embedding_service: Optional[EmbeddingServiceInterface] = None,
    ):
        self.repository = repository
        self.knowledge_service = knowledge_service
        self.embedding_service = embedding_service

    @staticmethod
    def _invalidate_matching_cache() -> None:
        """Invalida lógicamente las entradas de caché de matching tras cambios en el catálogo."""
        try:
            current = cache.get(CATALOG_CACHE_VERSION_KEY)
            new_version = (int(current) + 1) if current is not None else 2
            cache.set(CATALOG_CACHE_VERSION_KEY, new_version, timeout=None)
        except Exception as exc:
            logger.debug("Error incrementando versión de caché del catálogo: %s", str(exc))

    @staticmethod
    def _is_valid_embedding(vector: Optional[List[float]], expected_dim: Optional[int] = None) -> bool:
        if not vector:
            return False
        if expected_dim is None:
            try:
                from ml_services.registry import ModelRegistry
                expected_dim = ModelRegistry().get_model("embeddings").dimensions or 1024
            except Exception:
                expected_dim = 1024
        if len(vector) != expected_dim:
            return False
        return len(set(vector[:16])) > 1

    def _compute_clean_embedding(self, text_for_embedding: str) -> Optional[List[float]]:
        if not self.embedding_service or not text_for_embedding.strip():
            return None
        try:
            vector = self.embedding_service.get_embedding(text_for_embedding)
            return vector if self._is_valid_embedding(vector) else None
        except InfrastructureError:
            return None

    def register_material(self, dto: MaterialCreateDTO) -> MaterialDTO:
        if self.repository.exists_by_code(dto.codigo):
            raise ValidationError(f"El material con código '{dto.codigo}' ya existe en el catálogo.")

        texto_normalizado = dto.texto_breve.upper().strip()
        if self.knowledge_service:
            texto_normalizado = self.knowledge_service.normalize_units(dto.texto_breve)

        if dto.embedding is None:
            emb_text = _build_embedding_text(texto_normalizado, dto.texto_largo, dto.atributos)
            dto.embedding = self._compute_clean_embedding(emb_text)
        elif not self._is_valid_embedding(dto.embedding):
            dto.embedding = None

        if dto.categoria_id and self.knowledge_service:
            category = self.knowledge_service.repository.get_category_by_id(dto.categoria_id)
            if not category:
                raise NotFoundError(f"La categoría ID {dto.categoria_id} no existe.")
            self.knowledge_service.validate_attributes_against_schema(
                category.schema_atributos, dto.atributos
            )

        created = self.repository.create(dto, texto_normalizado=texto_normalizado)
        self._invalidate_matching_cache()
        return created

    def register_draft_material(
        self,
        texto_breve: str,
        unidad: str = "UND",
        categoria_id: Optional[int] = None,
        atributos: Optional[Dict[str, Any]] = None,
        codigo_provisional: Optional[str] = None,
    ) -> MaterialDTO:
        """Crea un material en estado DRAFT desde la aprobación de un especialista."""
        code = (codigo_provisional or f"DRAFT-{uuid.uuid4().hex[:8]}").upper().strip()
        while self.repository.exists_by_code(code):
            code = f"DRAFT-{uuid.uuid4().hex[:8]}".upper()

        dto = MaterialCreateDTO(
            codigo=code,
            texto_breve=texto_breve,
            unidad=unidad,
            categoria_id=categoria_id,
            estado=MaterialStatus.DRAFT,
            atributos=atributos or {},
        )
        return self.register_material(dto)

    def update_master_material(self, material_id: int, dto: MaterialMasterUpdateDTO) -> MaterialDTO:
        existing = self.repository.get_by_id(material_id)
        if not existing:
            raise NotFoundError(f"Material ID {material_id} no encontrado.")

        target_cat_id = dto.categoria_id if dto.categoria_id is not None else existing.categoria_id
        merged_attrs = {**(existing.atributos or {}), **(dto.atributos or {})}

        if target_cat_id and self.knowledge_service:
            category = self.knowledge_service.repository.get_category_by_id(target_cat_id)
            if not category:
                raise NotFoundError(f"La categoría ID {target_cat_id} no existe.")
            if dto.atributos is not None or dto.categoria_id is not None:
                self.knowledge_service.validate_attributes_against_schema(
                    category.schema_atributos, merged_attrs
                )

        text_changed = bool(dto.texto_breve and dto.texto_breve.strip() != existing.texto_breve)
        long_changed = bool(dto.texto_largo is not None and dto.texto_largo != (existing.texto_largo or ""))
        attrs_changed = dto.atributos is not None

        new_normalized = None
        new_embedding = None
        if text_changed or long_changed or attrs_changed:
            effective_breve = dto.texto_breve.strip() if dto.texto_breve else existing.texto_breve
            new_normalized = (
                self.knowledge_service.normalize_units(effective_breve)
                if self.knowledge_service
                else effective_breve.upper().strip()
            )
            effective_largo = dto.texto_largo if dto.texto_largo is not None else (existing.texto_largo or "")
            emb_text = _build_embedding_text(new_normalized, effective_largo, merged_attrs)
            new_embedding = self._compute_clean_embedding(emb_text)

        updated = self.repository.update_master(
            material_id=material_id,
            dto=dto,
            texto_normalizado=new_normalized,
            embedding=new_embedding,
        )
        self._invalidate_matching_cache()
        return updated

    def bulk_register_materials(
        self,
        dtos: List[MaterialCreateDTO],
        compute_embeddings: bool = True,
    ) -> int:
        if not dtos:
            return 0

        normalized_texts = [
            self.knowledge_service.normalize_units(dto.texto_breve)
            if self.knowledge_service
            else dto.texto_breve.upper().strip()
            for dto in dtos
        ]

        if compute_embeddings and self.embedding_service:
            missing_indices = [i for i, d in enumerate(dtos) if d.embedding is None]
            if missing_indices:
                texts_to_embed = [
                    _build_embedding_text(
                        normalized_texts[i],
                        dtos[i].texto_largo,
                        dtos[i].atributos,
                    )
                    for i in missing_indices
                ]
                vectors: List[List[float]] = []
                for start in range(0, len(texts_to_embed), EMBEDDING_BATCH_SIZE):
                    batch = texts_to_embed[start : start + EMBEDDING_BATCH_SIZE]
                    vectors.extend(self.embedding_service.get_embeddings_batch(batch))

                for idx, vec in zip(missing_indices, vectors):
                    dtos[idx].embedding = vec if self._is_valid_embedding(vec) else None

        created_count = self.repository.bulk_create(dtos, normalized_texts=normalized_texts)
        if created_count > 0:
            self._invalidate_matching_cache()
        return created_count

    def assign_category_to_materials(self, material_ids: List[int], category_id: int) -> int:
        if not material_ids:
            return 0
        return self.repository.assign_category_bulk(material_ids=material_ids, category_id=category_id)