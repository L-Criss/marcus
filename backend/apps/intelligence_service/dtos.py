# backend/apps/intelligence_service/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class PipelineInputDTO(BaseModel):
    raw_description: str = Field(..., min_length=3)

class PreprocessingOutputDTO(BaseModel):
    original_text: str
    normalized_text: str

class ClassificationOutputDTO(BaseModel):
    normalized_text: str
    category_name: str
    category_id: int
    confidence: float

class ExtractionOutputDTO(BaseModel):
    category_name: str
    category_id: int
    attributes: Dict[str, Any]

class EmbeddingOutputDTO(BaseModel):
    normalized_text: str
    embedding: List[float]

class ScoredCandidateDTO(BaseModel):
    material_id: int
    codigo: str
    texto_breve: str
    semantic_score: float
    attribute_score: float
    final_score: float
    pricing_info: Optional[Dict[str, Any]] = None

class PipelineResponseDTO(BaseModel):
    consulta: str
    categoria_identificada: str
    atributos_extraidos: Dict[str, Any]
    resultados: List[ScoredCandidateDTO]