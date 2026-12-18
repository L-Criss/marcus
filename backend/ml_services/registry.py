# backend/ml_services/registry.py
from pathlib import Path
from typing import Dict, Any, Optional, List
import os
import yaml
from pydantic import BaseModel, Field


class ModelSpec(BaseModel):
    model_id: str
    base_model: Optional[str] = None
    revision: str = "main"
    task: str
    adapter: str
    adapter_version: str = "1.0"
    runtime: str
    image: Optional[str] = None
    local_image: Optional[str] = None
    dockerfile: Optional[str] = None
    host: str
    internal_port: int
    host_port: int
    endpoint_path: str
    dimensions: Optional[int] = None
    query_prefix: str = ""
    document_prefix: str = ""
    hardware: str = "cpu"
    resources: Dict[str, Any] = Field(default_factory=dict)
    contract: Dict[str, Any] = Field(default_factory=dict)
    env: Dict[str, str] = Field(default_factory=dict)

    @property
    def internal_url(self) -> str:
        return f"http://{self.host}:{self.internal_port}{self.endpoint_path}"

    @property
    def host_url(self) -> str:
        return f"http://localhost:{self.host_port}{self.endpoint_path}"


class DatabaseVectorConfig(BaseModel):
    vector_dimensions: int = 1024


class AIModelsConfig(BaseModel):
    version: str = "1.0"
    database: DatabaseVectorConfig = Field(default_factory=DatabaseVectorConfig)
    active_profile: Dict[str, str]
    models: Dict[str, Dict[str, ModelSpec]]


def resolve_config_path(custom_path: Optional[str] = None) -> Path:
    if custom_path:
        return Path(custom_path)
    env_path = os.getenv("AI_MODELS_CONFIG_PATH")
    if env_path:
        return Path(env_path)
    # backend/ml_services/registry.py -> raíz del repositorio
    repo_root = Path(__file__).resolve().parents[2]
    candidate = repo_root / "ai_models.yml"
    if candidate.exists():
        return candidate
    # Fallback dentro del contenedor backend (/app)
    app_candidate = Path("/app/ai_models.yml")
    if app_candidate.exists():
        return app_candidate
    return candidate


class ModelRegistry:
    """Registro centralizado de modelos de IA dirigido por ai_models.yml."""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = resolve_config_path(config_path)
        if not self.config_path.exists():
            raise FileNotFoundError(f"No se encontró el archivo de configuración de modelos: {self.config_path}")
        with self.config_path.open("r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        self.config = AIModelsConfig(**raw)

    def get_active_key(self, component: str) -> str:
        if component not in self.config.active_profile:
            raise KeyError(f"El componente '{component}' no está definido en active_profile.")
        return self.config.active_profile[component]

    def get_model(self, component: str, key: Optional[str] = None) -> ModelSpec:
        selected_key = key or self.get_active_key(component)
        group = self.config.models.get(component)
        if not group:
            raise KeyError(f"No existe la sección '{component}' en ai_models.yml.")
        spec = group.get(selected_key)
        if not spec:
            raise KeyError(
                f"El modelo '{selected_key}' no existe bajo '{component}'. "
                f"Opciones disponibles: {list(group.keys())}"
            )
        return spec

    def validate_compatibility(self, allow_dim_change: bool = False) -> List[str]:
        """Valida que los modelos activos sean compatibles entre sí y con pgvector."""
        warnings: List[str] = []
        emb = self.get_model("embeddings")
        db_dims = self.config.database.vector_dimensions

        if emb.dimensions is None:
            raise ValueError("El modelo de embeddings activo debe declarar 'dimensions'.")
        if emb.dimensions != db_dims:
            msg = (
                f"Incompatibilidad de dimensiones vectoriales: el modelo '{emb.model_id}' "
                f"produce {emb.dimensions} dims, pero la base de datos espera {db_dims} dims. "
                "Ejecuta una migración de esquema antes de activar este modelo en producción."
            )
            if not allow_dim_change:
                raise ValueError(msg)
            warnings.append(msg)

        for comp in ("embeddings", "reranker", "ner", "llm"):
            self.get_model(comp)

        return warnings

    def export_env_map(self, use_internal_urls: bool = True) -> Dict[str, str]:
        """Genera el diccionario de variables de entorno para docker-compose (.env.models)."""
        emb = self.get_model("embeddings")
        rer = self.get_model("reranker")
        ner = self.get_model("ner")
        llm = self.get_model("llm")

        return {
            "AI_MODELS_CONFIG_VERSION": self.config.version,
            "EMBEDDING_PROFILE_KEY": self.get_active_key("embeddings"),
            "EMBEDDING_MODEL_ID": emb.model_id,
            "EMBEDDING_IMAGE": emb.image or emb.local_image or "",
            "EMBEDDING_PORT": str(emb.host_port),
            "EMBEDDING_DIMENSIONS": str(emb.dimensions or 1024),
            "BGE_M3_API_URL": emb.internal_url if use_internal_urls else emb.host_url,
            "RERANKER_PROFILE_KEY": self.get_active_key("reranker"),
            "RERANKER_MODEL_ID": rer.model_id,
            "RERANKER_IMAGE": rer.image or rer.local_image or "",
            "RERANKER_PORT": str(rer.host_port),
            "BGE_RERANKER_API_URL": rer.internal_url if use_internal_urls else rer.host_url,
            "GLINER_PROFILE_KEY": self.get_active_key("ner"),
            "GLINER_MODEL_ID": ner.model_id,
            "GLINER_LOCAL_IMAGE": ner.local_image or "",
            "GLINER_DOCKERFILE": ner.dockerfile or "",
            "GLINER_PORT": str(ner.host_port),
            "GLINER_API_URL": ner.internal_url if use_internal_urls else ner.host_url,
            "LLM_PROFILE_KEY": self.get_active_key("llm"),
            "OLLAMA_MODEL_NAME": llm.model_id,
            "OLLAMA_BASE_MODEL": llm.base_model or llm.model_id,
            "OLLAMA_LOCAL_IMAGE": llm.local_image or "",
            "OLLAMA_DOCKERFILE": llm.dockerfile or "",
            "OLLAMA_PORT": str(llm.host_port),
            "OLLAMA_API_URL": llm.internal_url if use_internal_urls else llm.host_url,
        }