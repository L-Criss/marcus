# backend/apps/catalog_service/dtos.py
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class MaterialCreateDTO(BaseModel):
    codigo: str
    texto_breve: str
    texto_largo: str = ""
    unidad: str
    categoria_id: Optional[int] = None
    estado: str = "ACTIVE"
    numero_almacen: Optional[str] = None
    centro_costos: Optional[str] = None
    atributos: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None
    texto_normalizado: Optional[str] = None

    def model_post_init(self, __context: Any) -> None:
        if self.numero_almacen:
            self.atributos["numero_almacen"] = self.numero_almacen
        if self.centro_costos:
            self.atributos["centro_costos"] = self.centro_costos


class DraftMaterialCreateDTO(BaseModel):
    """DTO para incorporar un nuevo material sin coincidencia desde el flujo BOM."""
    codigo_provisional: str
    texto_breve: str
    texto_largo: Optional[str] = None
    unidad: str = "UND"
    categoria_id: Optional[int] = None
    atributos: Dict[str, Any] = Field(default_factory=dict)


class MaterialMasterUpdateDTO(BaseModel):
    """DTO para actualización posterior del maestro corporativo."""
    texto_breve: Optional[str] = None
    texto_largo: Optional[str] = None
    unidad: Optional[str] = None
    categoria_id: Optional[int] = None
    estado: Optional[str] = None
    atributos: Optional[Dict[str, Any]] = None


class MaterialDTO(BaseModel):
    id: int
    codigo: str
    texto_breve: str
    texto_largo: Optional[str] = None
    texto_normalizado: str
    unidad: str
    categoria_id: Optional[int] = None
    estado: str
    atributos: Dict[str, Any]


class MaterialSearchResultDTO(BaseModel):
    id: int
    codigo: str
    texto_breve: str
    texto_largo: Optional[str] = None
    unidad: str
    categoria_id: Optional[int] = None
    estado: str
    atributos: Dict[str, Any]
    score_similitud: float