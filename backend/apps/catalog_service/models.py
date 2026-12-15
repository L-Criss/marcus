# backend/apps/catalog_service/models.py
from django.db import models
from pgvector.django import VectorField

class Material(models.Model):
    codigo = models.CharField(max_length=50, unique=True, db_index=True)
    texto_breve = models.CharField(max_length=255)
    texto_largo = models.TextField()
    unidad = models.CharField(max_length=20)
    
    # Desacoplamiento lógico: Almacenamos el ID de la categoría como entero
    # para no generar una FK rígida en código hacia el módulo de knowledge
    #categoria_id = models.IntegerField(db_index=True)
    # OPCIONAL: Se permite NULL durante la carga inicial en frío
    categoria_id = models.IntegerField(null=True, blank=True, db_index=True)
    
    # Atributos variables normalizados (JSONB nativo de Postgres)
    #+ Metadatos de Negocio (almacén, centro de costos, precio)
    atributos = models.JSONField(default=dict, blank=True)
    
    # Vector Embedding para BGE-M3 (1024 dimensiones)
    embedding = VectorField(dimensions=1024, null=True, blank=True)
    
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "catalog_materials"

    def __str__(self) -> str:
        return f"[{self.codigo}] {self.texto_breve}"