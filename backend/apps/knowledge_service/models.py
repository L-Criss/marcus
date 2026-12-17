# backend/apps/knowledge_service/models.py
from django.db import models
from pgvector.django import VectorField


class Category(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    schema_atributos = models.JSONField(
        help_text="Esquema JSON que define los atributos obligatorios y permitidos para esta categoría."
    )
    centroid_embedding = VectorField(dimensions=1024, null=True, blank=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "knowledge_categories"
        verbose_name_plural = "Categories"

    def __str__(self) -> str:
        return self.nombre


class Synonym(models.Model):
    termino = models.CharField(max_length=100, db_index=True)
    equivalente = models.CharField(max_length=100)

    class Meta:
        db_table = "knowledge_synonyms"
        unique_together = ("termino", "equivalente")

    def __str__(self) -> str:
        return f"{self.termino} -> {self.equivalente}"