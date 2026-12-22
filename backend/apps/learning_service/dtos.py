# backend/apps/learning_service/dtos.py
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List


class FeedbackSubmitDTO(BaseModel):
    matching_item_id: Optional[int] = None
    query_texto: str
    categoria_sugerida: str = "GENERAL"
    atributos_sugeridos: Dict[str, Any] = Field(default_factory=dict)
    atributos_corregidos: Optional[Dict[str, Any]] = None
    material_sugerido_id: Optional[int] = None
    material_seleccionado_id: Optional[int] = None
    crear_nuevo_material: bool = False
    nuevo_codigo_provisional: Optional[str] = None
    nueva_unidad: str = "UND"


class DatasetSummaryDTO(BaseModel):
    version: str
    tipo_modelo: str
    total_ejemplos: int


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