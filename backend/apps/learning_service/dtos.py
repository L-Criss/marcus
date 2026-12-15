# backend/apps/learning_service/dtos.py
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional

class FeedbackSubmitDTO(BaseModel):
    query_texto: str
    categoria_sugerida: str
    atributos_sugeridos: Dict[str, Any]
    atributos_corregidos: Optional[Dict[str, Any]] = None
    material_sugerido_id: int
    material_seleccionado_id: int

class DatasetSummaryDTO(BaseModel):
    version: str
    tipo_modelo: str
    total_ejemplos: int

# NUEVO: DTOs para el flujo de agrupamiento e inferencia de taxonomías
class CategoryProposalDTO(BaseModel):
    suggested_category_name: str
    suggested_attributes: List[str]
    sample_texts: List[str]
    total_items: int
    material_ids: List[int]

class ApproveCategoryDTO(BaseModel):
    suggested_name: str
    suggested_attributes: List[str]
    material_ids: List[int]