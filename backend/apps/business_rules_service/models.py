# backend/apps/business_rules_service/models.py
from django.db import models


class MatchMode(models.TextChoices):
    EXACT_CANONICAL = "EXACT_CANONICAL", "Exacto sin separadores (guiones/espacios)"
    CONTAINS = "CONTAINS", "Contiene"


class BusinessRule(models.Model):
    nombre = models.CharField(max_length=100, unique=True)
    clave_columna = models.CharField(max_length=60, unique=True, db_index=True)
    descripcion_ia = models.TextField(
        blank=True,
        default="",
        help_text="Etiqueta/instrucción breve para que GLiNER/Qwen reconozcan este campo en texto libre.",
    )
    patron_regex_opcional = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Expresión regular opcional para extracción determinista rápida antes de llamar a IA.",
    )
    modo_coincidencia = models.CharField(
        max_length=20,
        choices=MatchMode.choices,
        default=MatchMode.EXACT_CANONICAL,
    )
    prioridad = models.IntegerField(default=1)
    activa_por_defecto = models.BooleanField(default=False)
    activo = models.BooleanField(default=True, db_index=True)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "business_rules"
        ordering = ["prioridad", "id"]

    def __str__(self) -> str:
        return f"{self.nombre} ({self.clave_columna})"