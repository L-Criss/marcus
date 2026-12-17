# backend/apps/knowledge_service/dtos.py
from pydantic import BaseModel
from typing import Dict, Any, Optional, List


class CategoryDTO(BaseModel):
    id: int
    nombre: str
    schema_atributos: Dict[str, Any]
    centroid_embedding: Optional[List[float]] = None


class CategoryCreateDTO(BaseModel):
    nombre: str
    schema_atributos: Dict[str, Any]


class SynonymDTO(BaseModel):
    id: int
    termino: str
    equivalente: str