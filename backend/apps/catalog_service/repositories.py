# backend/apps/catalog_service/repositories.py
from typing import List, Optional
from django.contrib.postgres.search import SearchVector
from shared.exceptions import NotFoundError
from .models import Material
from .dtos import MaterialCreateDTO, MaterialDTO, MaterialMasterUpdateDTO


class MaterialRepository:
    def exists_by_code(self, codigo: str) -> bool:
        return Material.objects.filter(codigo=codigo.upper().strip()).exists()

    def get_by_id(self, material_id: int) -> Optional[MaterialDTO]:
        try:
            m = Material.objects.get(id=material_id)
            return self._to_dto(m)
        except Material.DoesNotExist:
            return None

    def create(self, dto: MaterialCreateDTO, texto_normalizado: Optional[str] = None) -> MaterialDTO:
        norm_text = (texto_normalizado or dto.texto_normalizado or dto.texto_breve).upper().strip()
        material = Material.objects.create(
            codigo=dto.codigo.upper().strip(),
            texto_breve=dto.texto_breve.strip(),
            texto_normalizado=norm_text,
            texto_largo=dto.texto_largo,
            unidad=dto.unidad.upper().strip(),
            categoria_id=dto.categoria_id,
            estado=dto.estado,
            atributos=dto.atributos,
            embedding=dto.embedding,
        )
        Material.objects.filter(id=material.id).update(
            search_vector=(
                SearchVector("codigo", weight="A", config="simple")
                + SearchVector("texto_normalizado", weight="A", config="simple")
                + SearchVector("texto_largo", weight="B", config="simple")
            )
        )
        return self._to_dto(material)

    def bulk_create(
        self,
        dtos: List[MaterialCreateDTO],
        normalized_texts: Optional[List[str]] = None,
    ) -> int:
        codes = [d.codigo.upper().strip() for d in dtos]
        norm_list = normalized_texts or [
            (d.texto_normalizado or d.texto_breve).upper().strip() for d in dtos
        ]
        materials = [
            Material(
                codigo=d.codigo.upper().strip(),
                texto_breve=d.texto_breve.strip(),
                texto_normalizado=norm.upper().strip(),
                texto_largo=d.texto_largo,
                unidad=d.unidad.upper().strip(),
                categoria_id=d.categoria_id,
                estado=d.estado,
                atributos=d.atributos,
                embedding=d.embedding,
            )
            for d, norm in zip(dtos, norm_list)
        ]
        created = Material.objects.bulk_create(materials, ignore_conflicts=True, batch_size=500)
        if created:
            Material.objects.filter(codigo__in=codes, search_vector__isnull=True).update(
                search_vector=(
                    SearchVector("codigo", weight="A", config="simple")
                    + SearchVector("texto_normalizado", weight="A", config="simple")
                    + SearchVector("texto_largo", weight="B", config="simple")
                )
            )
        return len(created)

    def assign_category_bulk(self, material_ids: List[int], category_id: int) -> int:
        return Material.objects.filter(id__in=material_ids).update(categoria_id=category_id)

    def update_master(
        self,
        material_id: int,
        dto: MaterialMasterUpdateDTO,
        texto_normalizado: Optional[str] = None,
        embedding: Optional[List[float]] = None,
    ) -> MaterialDTO:
        try:
            material = Material.objects.get(id=material_id)
        except Material.DoesNotExist as exc:
            raise NotFoundError(f"El material con ID {material_id} no existe en el maestro.") from exc

        if dto.texto_breve is not None:
            material.texto_breve = dto.texto_breve.strip()
        if texto_normalizado is not None:
            material.texto_normalizado = texto_normalizado
        if dto.texto_largo is not None:
            material.texto_largo = dto.texto_largo
        if dto.unidad is not None:
            material.unidad = dto.unidad.upper().strip()
        if dto.categoria_id is not None:
            material.categoria_id = dto.categoria_id
        if dto.estado is not None:
            material.estado = dto.estado
        if dto.atributos is not None:
            merged = dict(material.atributos or {})
            merged.update(dto.atributos)
            material.atributos = merged
        if embedding is not None:
            material.embedding = embedding

        material.save()
        Material.objects.filter(id=material.id).update(
            search_vector=(
                SearchVector("codigo", weight="A", config="simple")
                + SearchVector("texto_normalizado", weight="A", config="simple")
                + SearchVector("texto_largo", weight="B", config="simple")
            )
        )
        return self._to_dto(material)

    def _to_dto(self, m: Material) -> MaterialDTO:
        return MaterialDTO(
            id=m.id,
            codigo=m.codigo,
            texto_breve=m.texto_breve,
            texto_largo=m.texto_largo or "",
            texto_normalizado=m.texto_normalizado,
            unidad=m.unidad,
            categoria_id=m.categoria_id,
            estado=m.estado,
            atributos=m.atributos or {},
        )