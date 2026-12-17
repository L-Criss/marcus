# backend/apps/knowledge_service/selectors.py
from typing import Dict, List
from .models import Synonym, Category
from .dtos import CategoryDTO


class KnowledgeSelector:
    def get_all_synonyms_mapping(self) -> Dict[str, str]:
        return {
            syn.termino.lower(): syn.equivalente.lower()
            for syn in Synonym.objects.all()
        }

    def list_all_categories(self) -> List[CategoryDTO]:
        return [
            CategoryDTO(
                id=c.id,
                nombre=c.nombre,
                schema_atributos=c.schema_atributos,
                centroid_embedding=list(c.centroid_embedding) if c.centroid_embedding is not None else None,
            )
            for c in Category.objects.all().order_by("nombre")
        ]