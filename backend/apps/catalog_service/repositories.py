# backend/apps/catalog_service/repositories.py
from typing import List
from .models import Material
from .dtos import MaterialCreateDTO, MaterialDTO

class MaterialRepository:
    def create(self, dto: MaterialCreateDTO) -> MaterialDTO:
        material = Material.objects.create(
            codigo=dto.codigo.upper().strip(),
            texto_breve=dto.texto_breve,
            texto_largo=dto.texto_largo,
            unidad=dto.unidad,
            categoria_id=dto.categoria_id,
            atributos=dto.atributos,
            embedding=dto.embedding
        )
        return self._to_dto(material)

    def bulk_create(self, dtos: List[MaterialCreateDTO]) -> int:
        """Inserción eficiente en lote utilizando bulk_create de Django ORM"""
        materials = [
            Material(
                codigo=d.codigo.upper().strip(),
                texto_breve=d.texto_breve,
                texto_largo=d.texto_largo,
                unidad=d.unidad,
                categoria_id=d.categoria_id,
                atributos=d.atributos,
                embedding=d.embedding
            )
            for d in dtos
        ]
        created = Material.objects.bulk_create(materials, ignore_conflicts=True)
        return len(created)

    def _to_dto(self, m: Material) -> MaterialDTO:
        return MaterialDTO(
            id=m.id,
            codigo=m.codigo,
            texto_breve=m.texto_breve,
            unidad=m.unidad,
            categoria_id=m.categoria_id,
            atributos=m.atributos
        )