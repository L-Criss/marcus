# backend/apps/knowledge_service/repositories.py
from typing import Optional
from .models import Category, Synonym
from .dtos import CategoryDTO, CategoryCreateDTO


class KnowledgeRepository:
    def create_category(self, dto: CategoryCreateDTO) -> CategoryDTO:
        category = Category.objects.create(
            nombre=dto.nombre.upper().strip(),
            schema_atributos=dto.schema_atributos,
        )
        return self._to_category_dto(category)

    def get_category_by_id(self, category_id: int) -> Optional[CategoryDTO]:
        try:
            category = Category.objects.get(id=category_id)
            return self._to_category_dto(category)
        except Category.DoesNotExist:
            return None

    def get_category_by_name(self, name: str) -> Optional[CategoryDTO]:
        try:
            category = Category.objects.get(nombre__iexact=name.strip())
            return self._to_category_dto(category)
        except Category.DoesNotExist:
            return None

    def create_synonym(self, termino: str, equivalente: str) -> Synonym:
        synonym, _ = Synonym.objects.get_or_create(
            termino=termino.lower().strip(),
            equivalente=equivalente.lower().strip(),
        )
        return synonym

    def _to_category_dto(self, category: Category) -> CategoryDTO:
        return CategoryDTO(
            id=category.id,
            nombre=category.nombre,
            schema_atributos=category.schema_atributos,
            centroid_embedding=(
                list(category.centroid_embedding)
                if category.centroid_embedding is not None
                else None
            ),
        )