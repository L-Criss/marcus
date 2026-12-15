# backend/apps/catalog_service/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class MaterialCreateDTO(BaseModel):
    codigo: str
    texto_breve: str
    texto_largo: str
    unidad: str
    #categoria_id: int
    categoria_id: Optional[int] = None  # <-- Opcional para carga en frío
    # Nuevos campos del inventario
    precio_unitario: Optional[float] = 0.0
    numero_almacen: Optional[str] = None
    centro_costos: Optional[str] = None

    atributos: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None
     
    def model_post_init(self, __context: Any) -> None:
        """Empaqueta automáticamente metadatos operativos dentro de 'atributos' si no existen"""
        if self.precio_unitario:
            self.atributos["precio_unitario"] = self.precio_unitario
        if self.numero_almacen:
            self.atributos["numero_almacen"] = self.numero_almacen
        if self.centro_costos:
            self.atributos["centro_costos"] = self.centro_costos

class MaterialDTO(BaseModel):
    id: int
    codigo: str
    texto_breve: str
    unidad: str
    categoria_id: int
    atributos: Dict[str, Any]

# NUEVO: DTO de respuesta para búsquedas vectoriales con Score de Similitud
class MaterialSearchResultDTO(BaseModel):
    id: int
    codigo: str
    texto_breve: str
    unidad: str
    categoria_id: int
    atributos: Dict[str, Any]
    score_similitud: float

#Crea los objetos de transferencia para representar las sugerencias que la IA generará
class CategoryProposalDTO(BaseModel):
    proposal_id: str
    suggested_category_name: str
    suggested_attributes: List[str]
    sample_texts: List[str]
    total_items: int
    material_ids: List[int]

class ApproveCategoryDTO(BaseModel):
    suggested_name: str
    suggested_attributes: List[str]
    material_ids: List[int]