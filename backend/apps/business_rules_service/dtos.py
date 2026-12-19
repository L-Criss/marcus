# backend/apps/business_rules_service/dtos.py
from typing import Optional
from pydantic import BaseModel, Field


class BusinessRuleDTO(BaseModel):
    id: int
    nombre: str
    clave_columna: str
    descripcion_ia: str = ""
    patron_regex_opcional: str = ""
    modo_coincidencia: str = "EXACT_CANONICAL"
    prioridad: int = 1
    activa_por_defecto: bool = False
    activo: bool = True


class BusinessRuleCreateDTO(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=100)
    clave_columna: str = Field(..., min_length=2, max_length=60)
    descripcion_ia: str = ""
    patron_regex_opcional: str = ""
    modo_coincidencia: str = "EXACT_CANONICAL"
    prioridad: int = 1
    activa_por_defecto: bool = False


class BusinessRuleUpdateDTO(BaseModel):
    nombre: Optional[str] = None
    descripcion_ia: Optional[str] = None
    patron_regex_opcional: Optional[str] = None
    modo_coincidencia: Optional[str] = None
    prioridad: Optional[int] = None
    activa_por_defecto: Optional[bool] = None
    activo: Optional[bool] = None