# backend/apps/knowledge_service/dtos.py
from pydantic import BaseModel, Field
from typing import Dict, Any

class CategoryDTO(BaseModel):
    id: int
    nombre: str
    schema_atributos: Dict[str, Any]

class CategoryCreateDTO(BaseModel):
    nombre: str
    schema_atributos: Dict[str, Any]

class SynonymDTO(BaseModel):
    id: int
    termino: str
    equivalente: str