# backend/shared/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any

class ProcessedTextDTO(BaseModel):
    original_text: str
    normalized_text: str
    language: str = "es"

class MaterialAttributeDTO(BaseModel):
    category_name: str
    confidence: float
    attributes: Dict[str, Any] = Field(default_factory=dict)