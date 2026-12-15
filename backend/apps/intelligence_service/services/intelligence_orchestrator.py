# backend/apps/intelligence_service/services/intelligence_orchestrator.py
from typing import List
from shared.interfaces import LLMServiceInterface, EmbeddingServiceInterface, NERServiceInterface
from apps.knowledge_service.services import KnowledgeService
from apps.catalog_service.selectors import MaterialSelector

from ..dtos import PipelineInputDTO, PipelineResponseDTO


class IntelligenceOrchestrator:
    def __init__(
        self,
        llm_service: LLMServiceInterface,
        embedding_service: EmbeddingServiceInterface,
        ner_service: NERServiceInterface,
        knowledge_service: KnowledgeService,
        material_selector: MaterialSelector
    ):
        # Inicializar sub-pipelines internos
        self.preprocessing_pipe = PreprocessingPipeline(llm_service, knowledge_service)
        self.classification_pipe = ClassificationPipeline(embedding_service, knowledge_service.selector)
        self.extraction_pipe = ExtractionPipeline(ner_service, llm_service)
        self.reranking_pipe = RerankingPipeline()
        
        # Guardar dependencias de infraestructura/catálogo
        self.embedding_service = embedding_service
        self.material_selector = material_selector
        self.knowledge_service = knowledge_service

    def process_bom_description(self, input_dto: PipelineInputDTO) -> PipelineResponseDTO:
        """Pipeline completo: Análisis, Búsqueda Vectorial y Re-ranking."""
        # Paso 1: Preprocesamiento e Infraestructura de Lenguaje
        preprocessed = self.preprocessing_pipe.execute(input_dto)
        
        # Paso 2: Clasificación de Categoría Industrial
        classification = self.classification_pipe.execute(preprocessed)
        
        # Obtener el esquema de la categoría real para la extracción
        category_dto = None
        if classification and getattr(classification, 'category_id', None):
            category_dto = self.knowledge_service.repository.get_category_by_id(classification.category_id)

        # Extraer atributos (ExtractionPipeline debe tolerar category_dto=None)
        # Paso 3: Extracción de Atributos Específicos usando el Esquema Taxonómico
        extraction = self.extraction_pipe.execute(classification, category_dto)
        
        # Paso 4: Generación de Embeddings densos con BGE-M3
        query_vector = self.embedding_service.get_embedding(preprocessed.normalized_text)
        
        # Paso 5: Búsqueda Vectorial Semántica usando pgvector (Invocación inter-modular)
        candidates = self.material_selector.find_similar_materials(target_embedding=query_vector, limit=50)
        
        # Paso 6: Re-ranking Cruzado (Semántica + Atributos)
        final_results = self.reranking_pipe.execute(
            query=preprocessed.normalized_text,
            candidates=candidates,
            target_attributes=extraction.attributes
        )
        
        return PipelineResponseDTO(
            consulta=input_dto.raw_description,
            categoria_identificada=getattr(classification, "category_name", "SIN CATEGORÍA"),
            atributos_extraidos=extraction.attributes if extraction else {},
            resultados=final_results
        )
        

    def get_text_embedding(self, raw_text: str) -> List[float]:
        """Método liviano para generar solo el vector embedding (usado por catalog_service)."""
        # 1. Normalizar texto usando knowledge_service
        normalized_text = self.knowledge_service.normalize_units(raw_text)
        # 2. Generar y retornar el vector
        return self.embedding_service.get_embedding(normalized_text)