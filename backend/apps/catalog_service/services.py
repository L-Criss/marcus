# backend/apps/catalog_service/services.py
from typing import List
from shared.exceptions import ValidationError
from .repositories import MaterialRepository
from .dtos import MaterialCreateDTO, MaterialDTO

from apps.knowledge_service.services import KnowledgeService
from apps.intelligence_service.services.intelligence_orchestrator import IntelligenceOrchestrator


class CatalogService:
    def __init__(
        self, 
        repository: MaterialRepository, 
        knowledge_service: KnowledgeService,
        intelligence_service: IntelligenceOrchestrator
    ):
        self.repository = repository
        self.knowledge_service = knowledge_service
        self.intelligence_service = intelligence_service

    def register_material(self, dto: MaterialCreateDTO) -> MaterialDTO:
        # 1. Autogenerar embedding con BGE-M3 si no viene definido en el DTO
        if not dto.embedding:
            dto.embedding = self.intelligence_service.get_text_embedding(dto.texto_breve)

        # 2. La validación de categoría SOLO se ejecuta si el cliente envió un categoria_id
        if dto.categoria_id is not None:
            category_knowledge = self.knowledge_service.repository.get_category_by_id(dto.categoria_id)
            if not category_knowledge:
                raise ValidationError(f"La categoría con ID {dto.categoria_id} no existe.")

            # 3. Validar estructura de atributos variables usando la regla de negocio
            self.knowledge_service.validate_attributes_against_schema(
                schema=category_knowledge.schema_atributos,
                attributes=dto.atributos
            )

        # 4. Persistir en base de datos
        return self.repository.create(dto)

    def bulk_register_materials(self, dtos: List[MaterialCreateDTO]) -> int:
        """
        Genera embeddings para todo el lote e inserta masivamente en el catálogo maestro.
        """
        for dto in dtos:
            if not dto.embedding:
                dto.embedding = self.intelligence_service.get_text_embedding(dto.texto_breve)

        return self.repository.bulk_create(dtos)