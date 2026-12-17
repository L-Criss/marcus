# backend/apps/learning_service/models.py
from django.db import models


class ResolutionType(models.TextChoices):
    ACCEPTED = "ACCEPTED", "Sugerencia Top-1 Aceptada"
    CORRECTED = "CORRECTED", "Corregido por Especialista"
    NEW_MATERIAL = "NEW_MATERIAL", "Derivado a Alta de Nuevo Material"


class UserFeedback(models.Model):
    matching_item_id = models.IntegerField(null=True, blank=True, db_index=True)
    query_texto = models.TextField(help_text="Descripción normalizada o original consultada.")
    categoria_sugerida = models.CharField(max_length=100, default="GENERAL")

    atributos_sugeridos = models.JSONField(default=dict, blank=True)
    atributos_corregidos = models.JSONField(null=True, blank=True)

    material_sugerido_id = models.IntegerField(null=True, blank=True)
    material_seleccionado_id = models.IntegerField(null=True, blank=True)

    texto_positivo = models.TextField(blank=True, default="")
    texto_negativo = models.TextField(blank=True, default="")

    tipo_resolucion = models.CharField(
        max_length=20,
        choices=ResolutionType.choices,
        default=ResolutionType.ACCEPTED,
    )
    es_correcto = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "learning_user_feedback"
        ordering = ["-fecha_creacion"]


class FineTuningDataset(models.Model):
    version = models.CharField(max_length=20, unique=True)
    tipo_modelo = models.CharField(max_length=50, choices=[("RERANKER", "BGE Reranker"), ("NER", "GLiNER")])
    archivo_jsonl = models.FileField(upload_to="datasets_ft/")
    total_ejemplos = models.IntegerField()
    fecha_generacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "learning_ft_datasets"