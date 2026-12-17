# backend/apps/catalog_service/models.py
from django.db import models
from django.contrib.postgres.search import SearchVectorField
from django.contrib.postgres.indexes import GinIndex
from pgvector.django import VectorField, HnswIndex


class MaterialStatus(models.TextChoices):
    DRAFT = "DRAFT", "Borrador (Pendiente de Enriquecimiento)"
    ACTIVE = "ACTIVE", "Activo en Maestro"
    DEPRECATED = "DEPRECATED", "Obsoleto"


class Material(models.Model):
    codigo = models.CharField(max_length=50, unique=True, db_index=True)
    texto_breve = models.CharField(max_length=255)
    texto_normalizado = models.CharField(max_length=255, blank=True, default="", db_index=True)
    texto_largo = models.TextField(blank=True, default="")
    unidad = models.CharField(max_length=20)

    categoria_id = models.IntegerField(null=True, blank=True, db_index=True)

    estado = models.CharField(
        max_length=20,
        choices=MaterialStatus.choices,
        default=MaterialStatus.ACTIVE,
        db_index=True,
    )

    atributos = models.JSONField(default=dict, blank=True)
    search_vector = SearchVectorField(null=True, blank=True)
    embedding = VectorField(dimensions=1024, null=True, blank=True)

    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "catalog_materials"
        ordering = ["-fecha_creacion"]
        indexes = [
            HnswIndex(
                name="idx_material_embedding_hnsw",
                fields=["embedding"],
                m=16,
                ef_construction=64,
                opclasses=["vector_cosine_ops"],
            ),
            GinIndex(name="idx_material_atributos_gin", fields=["atributos"]),
            GinIndex(name="idx_material_search_vec_gin", fields=["search_vector"]),
        ]

    def __str__(self) -> str:
        return f"[{self.codigo}] {self.texto_breve} ({self.estado})"