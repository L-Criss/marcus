# backend/apps/learning_service/models.py
from django.db import models

class UserFeedback(models.Model):
    query_texto = models.TextField(help_text="La descripción cruda ingresada por el usuario.")
    categoria_sugerida = models.CharField(max_length=100)
    
    # Atributos que la IA extrajo originalmente en formato JSON
    atributos_sugeridos = models.JSONField()
    
    # Lo que el usuario corrigió (si aplica)
    atributos_corregidos = models.JSONField(null=True, blank=True)
    
    # Desacoplamiento de catálogo por IDs enteros
    material_sugerido_id = models.IntegerField(help_text="El Top 1 que el sistema recomendó.")
    material_seleccionado_id = models.IntegerField(help_text="El ID que el usuario terminó aceptando.")
    
    # Guardamos si fue una aceptación directa o una corrección manual
    es_correcto = models.BooleanField(default=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "learning_user_feedback"


class FineTuningDataset(models.Model):
    """Repositorio de Datasets curados listos para exportar a HuggingFace / LoRA."""
    version = models.CharField(max_length=20, unique=True)
    tipo_modelo = models.CharField(max_length=50, choices=[('RERANKER', 'BGE Reranker'), ('NER', 'GLiNER')])
    archivo_jsonl = models.FileField(upload_to="datasets_ft/")
    total_ejemplos = models.IntegerField()
    fecha_generacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "learning_ft_datasets"