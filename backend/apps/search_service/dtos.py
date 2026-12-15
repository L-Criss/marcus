#apps/search_service/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class SingleSearchRequestDTO(BaseModel):
    query: str = Field(..., description="Texto libre o especificación técnica a buscar")
    limit: Optional[int] = Field(default=10, ge=1, le=100)

class MatchCandidateDTO(BaseModel):
    id: int
    codigo: str
    texto_breve: str
    unidad: str
    categoria_id: int
    atributos: Dict[str, Any]
    score_similitud: float

class BulkItemResultDTO(BaseModel):
    item_id: int
    input_text: str
    cantidad: float
    best_match: Optional[MatchCandidateDTO] = None
    other_candidates: List[MatchCandidateDTO] = []

class BulkSearchResponseDTO(BaseModel):
    filename: str
    total_processed: int
    items: List[BulkItemResultDTO]