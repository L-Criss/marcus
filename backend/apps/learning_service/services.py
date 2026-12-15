# backend/apps/learning_service/services.py
import json
from typing import List
from django.core.files.base import ContentFile
from .repositories import LearningRepository
from .selectors import LearningSelector
from .models import FineTuningDataset
from .dtos import DatasetSummaryDTO, CategoryProposalDTO
from apps.catalog_service.selectors import MaterialSelector
from ml_services.clustering.dbscan_service import ClusteringEngine
# Importaciones de los modelos puros desde ml_services
from ml_services.clustering.dbscan import DBSCANEngine
from ml_services.llm.qwen_service import QwenInferenceService
from apps.catalog_service.selectors import MaterialSelector

class LearningService:
    def __init__(self, repository: LearningRepository, selector: LearningSelector):
        self.repository = repository
        self.selector = selector

        # Instanciamos nuestras herramientas puras de ML
        self.dbscan_engine = DBSCANEngine()
        self.llm_service = QwenInferenceService()

    def compile_reranker_dataset(self, version: str) -> DatasetSummaryDTO:
        """Aplica Active Learning para compilar un archivo JSONL listo para entrenamiento."""
        raw_samples = self.selector.get_hard_negatives_for_reranker()
        
        if not raw_samples:
            return DatasetSummaryDTO(version=version, tipo_modelo="RERANKER", total_ejemplos=0)
            
        # Formatear al estándar JSONL de Sentence-Transformers / BGE Reranker
        jsonl_lines = []
        for sample in raw_samples:
            # Estructura requerida: {"query": text, "pos": [text], "neg": [text]}
            # Nota: En un flujo productivo completo, aquí mapearías los IDs a sus textos breves reales
            line = {
                "query": sample["query"],
                "pos": [f"Material ID Real: {sample['positive']}"],
                "neg": [f"Material ID Falso Positivo: {sample['negative']}"]
            }
            jsonl_lines.append(json.dumps(line))
            
        file_content = "\n".join(jsonl_lines)
        
        # Guardar el artefacto binario en el sistema de almacenamiento
        ft_dataset = FineTuningDataset(
            version=version,
            tipo_modelo="RERANKER",
            total_ejemplos=len(jsonl_lines)
        )
        ft_dataset.archivo_jsonl.save(f"reranker_{version}.jsonl", ContentFile(file_content))
        ft_dataset.save()
        
        return DatasetSummaryDTO(
            version=ft_dataset.version,
            tipo_modelo=ft_dataset.tipo_modelo,
            total_ejemplos=ft_dataset.total_ejemplos
        )
    
    def discover_unmapped_categories(self) -> List[CategoryProposalDTO]:
        """
        Orquesta el flujo: BD -> DBSCAN (ML) -> Qwen (LLM) -> DTOs
        """
        catalog_sel = MaterialSelector()
        uncategorized = catalog_sel.get_uncategorized_materials()

        if not uncategorized:
            return []

        # Extraer listas planas para enviar al motor de ML
        ids = [m.id for m in uncategorized]
        embeddings = [m.embedding for m in uncategorized]
        text_by_id = {m.id: m.texto_breve for m in uncategorized}

        # PASO 1: Ejecutar la matemática con DBSCAN
        clustered_groups = self.dbscan_engine.cluster_vectors(
            material_ids=ids,
            embeddings=embeddings,
            eps=0.25,
            min_samples=3
        )

        proposals = []

        # PASO 2: El orquestador toma los resultados y llama a Qwen para cada grupo
        for cluster_id, cluster_material_ids in clustered_groups.items():
            # Obtener textos reales correspondientes a los IDs agrupados
            cluster_texts = [text_by_id[mid] for mid in cluster_material_ids]
            sample_texts = cluster_texts[:8]  # Tomamos una muestra de hasta 8 elementos

            # Bautizar el grupo usando Qwen
            llm_analysis = self._ask_qwen_for_category_name(sample_texts)

            proposals.append(CategoryProposalDTO(
                suggested_category_name=llm_analysis.get("category_name", "CATEGORÍA SIN NOMBRE"),
                suggested_attributes=llm_analysis.get("suggested_attributes", []),
                sample_texts=sample_texts,
                total_items=len(cluster_texts),
                material_ids=cluster_material_ids
            ))

        return proposals

    def _ask_qwen_for_category_name(self, samples: List[str]) -> dict:
        """Llamada directa al wrapper atómico de Qwen."""
        prompt = f"""
        Analiza este grupo de descripciones técnicas de materiales industriales:
        {samples}

        Determina el nombre de categoría principal en mayúsculas que agrupa a estos elementos
        y sugiere una lista de atributos clave.
        """
        
        schema = {
            "type": "object",
            "properties": {
                "category_name": {"type": "string"},
                "suggested_attributes": {
                    "type": "array",
                    "items": {"type": "string"}
                }
            },
            "required": ["category_name", "suggested_attributes"]
        }

        return self.llm_service.generate_structured(
            prompt=prompt,
            response_schema=schema,
            system_prompt="Eres un experto en taxonomía y catalogación industrial."
        )