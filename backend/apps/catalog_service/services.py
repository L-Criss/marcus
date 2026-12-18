# backend/apps/catalog_service/services.py
import uuid
from typing import List, Optional, Dict, Any
from shared.exceptions import ValidationError, NotFoundError, InfrastructureError
from shared.interfaces import EmbeddingServiceInterface
from .dtos import MaterialCreateDTO, MaterialDTO, MaterialMasterUpdateDTO
from .repositories import MaterialRepository
from .models import MaterialStatus
import logging
from django.core.cache import cache

logger = logging.getLogger(__name__)
CATALOG_CACHE_VERSION_KEY = "marcus:catalog_cache_version"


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

    def _compute_clean_embedding(self, normalized_text: str) -> Optional[List[float]]:
        if not self.embedding_service:
            return None
        try:
            vector = self.embedding_service.get_embedding(normalized_text)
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
            dto.embedding = self._compute_clean_embedding(texto_normalizado)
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

        new_normalized = None
        new_embedding = None
        if dto.texto_breve and dto.texto_breve.strip() != existing.texto_breve:
            new_normalized = (
                self.knowledge_service.normalize_units(dto.texto_breve)
                if self.knowledge_service
                else dto.texto_breve.upper().strip()
            )
            new_embedding = self._compute_clean_embedding(new_normalized)

        updated = self.repository.update_master(
            material_id=material_id,
            dto=dto,
            texto_normalizado=new_normalized,
            embedding=new_embedding,
        )
        self._invalidate_matching_cache()
        return updated

    def bulk_register_materials(self, dtos: List[MaterialCreateDTO]) -> int:
        if not dtos:
            return 0

        normalized_texts = [
            self.knowledge_service.normalize_units(dto.texto_breve)
            if self.knowledge_service
            else dto.texto_breve.upper().strip()
            for dto in dtos
        ]

        if self.embedding_service:
            missing_indices = [i for i, d in enumerate(dtos) if d.embedding is None]
            if missing_indices:
                texts_to_embed = [normalized_texts[i] for i in missing_indices]
                vectors = self.embedding_service.get_embeddings_batch(texts_to_embed)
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