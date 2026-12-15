# backend/apps/catalog_service/selectors.py
from typing import List
from pgvector.django import CosineDistance
from .models import Material
from .dtos import MaterialSearchResultDTO

class MaterialSelector:
    def find_similar_materials(self, target_embedding: List[float], limit: int = 50) -> List[MaterialSearchResultDTO]:
        """Ejecuta una búsqueda de vecinos más cercanos utilizando pgvector y calcula el score de similitud."""
        queryset = (
            Material.objects
            .annotate(distance=CosineDistance("embedding", target_embedding))
            .order_by("distance")[:limit]
        )
        
        return [
            MaterialSearchResultDTO(
                id=m.id,
                codigo=m.codigo,
                texto_breve=m.texto_breve,
                unidad=m.unidad,
                categoria_id=m.categoria_id,
                atributos=m.atributos,
                # Convertimos la distancia de coseno (0 a 2) en una escala de similitud de 0 a 1
                score_similitud=round(max(0.0, 1.0 - float(getattr(m, 'distance', 0))), 4)
            )
            for m in queryset
        ]
    
    def get_uncategorized_materials(self) -> List[Material]:
        """Obtiene todos los materiales persistidos que aún no tienen categoria_id asignado."""
        return list(
            Material.objects.filter(categoria_id__isnull=True)
            .exclude(embedding__isnull=True)
        )