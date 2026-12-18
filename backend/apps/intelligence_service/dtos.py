# backend/apps/intelligence_service/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class PipelineInputDTO(BaseModel):
    raw_description: str = Field(..., min_length=3)
    limit: int = Field(default=10, ge=1, le=50)


class PreprocessingOutputDTO(BaseModel):
    original_text: str
    normalized_text: str


class ClassificationOutputDTO(BaseModel):
    normalized_text: str
    category_name: str
    category_id: Optional[int] = None
    confidence: float


class ExtractionOutputDTO(BaseModel):
    category_name: str
    category_id: Optional[int] = None
    attributes: Dict[str, Any] = Field(default_factory=dict)


class EmbeddingOutputDTO(BaseModel):
    normalized_text: str
    embedding: List[float]


class ScoredCandidateDTO(BaseModel):
    material_id: int
    codigo: str
    texto_breve: str
    texto_largo: Optional[str] = ""
    unidad: str
    semantic_score: float
    attribute_score: float
    rerank_score: float
    final_score: float
    pricing_info: Optional[Dict[str, Any]] = None


class PipelineResponseDTO(BaseModel):
    consulta: str
    consulta_normalizada: str
    categoria_identificada: str
    atributos_extraidos: Dict[str, Any]
    resultados: List[ScoredCandidateDTO]