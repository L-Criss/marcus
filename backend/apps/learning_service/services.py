# backend/apps/learning_service/services.py
import json
import uuid
from typing import List, Dict, Any
from django.core.files.base import ContentFile
from django.db import transaction
from .repositories import LearningRepository
from .selectors import LearningSelector
from .models import FineTuningDataset
from .dtos import (
    DatasetSummaryDTO,
    CategoryProposalDTO,
    ApproveCategoryDTO,
    FeedbackSubmitDTO,
)
from apps.catalog_service.selectors import MaterialSelector
from apps.catalog_service.factories import CatalogFactory
from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.dtos import CategoryCreateDTO
from apps.intelligence_service.services.session_service import MatchingSessionService
from ml_services.clustering.dbscan_service import DBSCANEngine
from ml_services.factory import MLServiceFactory


class LearningService:
    def __init__(self, repository: LearningRepository, selector: LearningSelector):
        self.repository = repository
        self.selector = selector
        self.dbscan_engine = DBSCANEngine()
        self.llm_service = MLServiceFactory().build_llm_service()

    @transaction.atomic
    def record_specialist_decision(self, dto: FeedbackSubmitDTO) -> Dict[str, Any]:
        """Registra la decisión del especialista sin violar fronteras entre dominios."""
        catalog_service = CatalogFactory.build_service()
        catalog_selector = MaterialSelector()

        resolved_selected_id = dto.material_seleccionado_id
        texto_positivo = ""
        texto_negativo = ""

        # Si el especialista indica que no hay match válido, crear borrador DRAFT en el maestro
        if dto.crear_nuevo_material:
            codigo_prov = dto.nuevo_codigo_provisional or f"DRAFT-{uuid.uuid4().hex[:8].upper()}"
            draft_mat = catalog_service.register_draft_material(
                texto_breve=dto.query_texto[:255],
                unidad=dto.nueva_unidad,
                atributos=dto.atributos_corregidos or dto.atributos_sugeridos,
                codigo_provisional=codigo_prov,
            )
            resolved_selected_id = draft_mat.id
            texto_positivo = draft_mat.texto_breve

        # Resolver textos reales para el dataset de entrenamiento
        ids_to_lookup = [
            mid for mid in [dto.material_sugerido_id, resolved_selected_id] if mid is not None
        ]
        texts_map = catalog_selector.get_texts_by_ids(ids_to_lookup)

        if not texto_positivo and resolved_selected_id in texts_map:
            texto_positivo = texts_map[resolved_selected_id]
        if (
            dto.material_sugerido_id
            and dto.material_sugerido_id != resolved_selected_id
            and dto.material_sugerido_id in texts_map
        ):
            texto_negativo = texts_map[dto.material_sugerido_id]

        feedback = self.repository.save_feedback(
            dto=dto,
            texto_positivo=texto_positivo,
            texto_negativo=texto_negativo,
            resolved_selected_id=resolved_selected_id,
        )

        # Actualizar el estado de la sesión BOM si proviene de un MatchingItem
        if dto.matching_item_id:
            MatchingSessionService.mark_item_decision(
                matching_item_id=dto.matching_item_id,
                selected_material_id=resolved_selected_id,
                is_new_code=dto.crear_nuevo_material,
            )

        return {
            "feedback_id": feedback.id,
            "tipo_resolucion": feedback.tipo_resolucion,
            "material_final_id": resolved_selected_id,
        }

    @transaction.atomic
    def approve_category_proposal(self, dto: ApproveCategoryDTO) -> Dict[str, Any]:
        """Crea la categoría vía KnowledgeRepository y actualiza materiales vía CatalogService."""
        knowledge_repo = KnowledgeRepository()
        catalog_service = CatalogFactory.build_service()

        existing = knowledge_repo.get_category_by_name(dto.suggested_name)
        if existing:
            category = existing
        else:
            category = knowledge_repo.create_category(
                CategoryCreateDTO(
                    nombre=dto.suggested_name,
                    schema_atributos={"campos": dto.suggested_attributes},
                )
            )

        updated_count = catalog_service.assign_category_to_materials(
            material_ids=dto.material_ids,
            category_id=category.id,
        )

        return {
            "status": "Categoría aprobada e integrada",
            "categoria_id": category.id,
            "materiales_actualizados": updated_count,
        }

    def compile_reranker_dataset(self, version: str) -> DatasetSummaryDTO:
        raw_samples = self.selector.get_hard_negatives_for_reranker()
        if not raw_samples:
            return DatasetSummaryDTO(version=version, tipo_modelo="RERANKER", total_ejemplos=0)

        jsonl_lines = [
            json.dumps(
                {
                    "query": sample["query"],
                    "pos": [sample["positive"]],
                    "neg": [sample["negative"]],
                },
                ensure_ascii=False,
            )
            for sample in raw_samples
        ]

        file_content = "\n".join(jsonl_lines)
        ft_dataset = FineTuningDataset(
            version=version,
            tipo_modelo="RERANKER",
            total_ejemplos=len(jsonl_lines),
        )
        ft_dataset.archivo_jsonl.save(f"reranker_{version}.jsonl", ContentFile(file_content))
        ft_dataset.save()

        return DatasetSummaryDTO(
            version=ft_dataset.version,
            tipo_modelo=ft_dataset.tipo_modelo,
            total_ejemplos=ft_dataset.total_ejemplos,
        )

    def discover_unmapped_categories(self) -> List[CategoryProposalDTO]:
        catalog_sel = MaterialSelector()
        uncategorized = catalog_sel.get_uncategorized_materials()
        if not uncategorized:
            return []

        ids = [m.id for m in uncategorized]
        embeddings = [m.embedding for m in uncategorized]
        text_by_id = {m.id: m.texto_breve for m in uncategorized}

        clustered_groups = self.dbscan_engine.cluster_vectors(
            material_ids=ids,
            embeddings=embeddings,
            eps=0.25,
            min_samples=3,
        )

        proposals = []
        for _, cluster_material_ids in clustered_groups.items():
            cluster_texts = [text_by_id[mid] for mid in cluster_material_ids]
            sample_texts = cluster_texts[:8]
            llm_analysis = self._ask_qwen_for_category_name(sample_texts)

            proposals.append(
                CategoryProposalDTO(
                    suggested_category_name=llm_analysis.get("category_name", "CATEGORÍA SIN NOMBRE"),
                    suggested_attributes=llm_analysis.get("suggested_attributes", []),
                    sample_texts=sample_texts,
                    total_items=len(cluster_texts),
                    material_ids=cluster_material_ids,
                )
            )

        return proposals

    def _ask_qwen_for_category_name(self, samples: List[str]) -> dict:
        prompt = (
            f"Analiza este grupo de descripciones técnicas de materiales industriales:\n{samples}\n\n"
            "Determina el nombre de categoría principal en mayúsculas que agrupa a estos elementos "
            "y sugiere una lista de atributos clave."
        )
        schema = {
            "type": "object",
            "properties": {
                "category_name": {"type": "string"},
                "suggested_attributes": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["category_name", "suggested_attributes"],
        }
        return self.llm_service.generate_structured(
            prompt=prompt,
            response_schema=schema,
            system_prompt="Eres un experto en taxonomía y catalogación industrial.",
        )