# backend/apps/intelligence_service/models.py
from django.db import models


class SessionType(models.TextChoices):
    SINGLE = "SINGLE", "Consulta Individual"
    BOM_EXCEL = "BOM_EXCEL", "Archivo Excel BOM"


class SessionStatus(models.TextChoices):
    PROCESSING = "PROCESSING", "Procesando en Segundo Plano"
    READY_FOR_REVIEW = "READY_FOR_REVIEW", "Listo para Revisión del Especialista"
    FAILED = "FAILED", "Error en Procesamiento"
    CLOSED = "CLOSED", "Cerrado"


class ItemDecisionStatus(models.TextChoices):
    PENDING = "PENDING", "Pendiente de Decisión"
    MATCHED = "MATCHED", "Código Asignado por Especialista"
    NEW_CODE_REQUIRED = "NEW_CODE_REQUIRED", "Sin Coincidencia (Requiere Alta Nueva)"


class MatchingSession(models.Model):
    tipo = models.CharField(max_length=20, choices=SessionType.choices, default=SessionType.SINGLE)
    nombre_archivo = models.CharField(max_length=255, null=True, blank=True)
    estado = models.CharField(
        max_length=30,
        choices=SessionStatus.choices,
        default=SessionStatus.READY_FOR_REVIEW,
    )
    error_detalle = models.TextField(blank=True, default="")
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "intelligence_matching_sessions"
        ordering = ["-fecha_creacion"]


class MatchingItem(models.Model):
    session = models.ForeignKey(MatchingSession, on_delete=models.CASCADE, related_name="items")
    numero_linea = models.IntegerField(default=1)
    descripcion_original = models.TextField()
    descripcion_normalizada = models.TextField()
    cantidad = models.DecimalField(max_digits=12, decimal_places=3, default=1.0)
    categoria_inferida = models.CharField(max_length=100, default="GENERAL")
    atributos_extraidos = models.JSONField(default=dict, blank=True)
    estado_decision = models.CharField(
        max_length=30,
        choices=ItemDecisionStatus.choices,
        default=ItemDecisionStatus.PENDING,
        db_index=True,
    )
    material_seleccionado_id = models.IntegerField(null=True, blank=True)

    class Meta:
        db_table = "intelligence_matching_items"
        ordering = ["numero_linea"]


class MatchingCandidate(models.Model):
    item = models.ForeignKey(MatchingItem, on_delete=models.CASCADE, related_name="candidates")
    material_id = models.IntegerField(db_index=True)
    codigo_snapshot = models.CharField(max_length=50)
    texto_breve_snapshot = models.CharField(max_length=255)
    unidad_snapshot = models.CharField(max_length=20)
    ranking = models.IntegerField()
    score_semantico = models.FloatField()
    score_tecnico = models.FloatField()
    score_rerank = models.FloatField()
    score_final = models.FloatField()
    pricing_info = models.JSONField(null=True, blank=True)

    class Meta:
        db_table = "intelligence_matching_candidates"
        ordering = ["ranking"]

class MatchingRunMetric(models.Model):
    """Telemetría persistida por ejecución de matching (individual o ítem de lote)."""
    session = models.ForeignKey(
        MatchingSession,
        on_delete=models.CASCADE,
        related_name="run_metrics",
        null=True,
        blank=True,
    )
    item = models.ForeignKey(
        MatchingItem,
        on_delete=models.SET_NULL,
        related_name="run_metrics",
        null=True,
        blank=True,
    )
    strategy = models.CharField(max_length=40, db_index=True, default="funnel_hybrid")
    model_profile = models.JSONField(default=dict, blank=True)
    context_signature = models.CharField(max_length=64, db_index=True, default="")
    total_latency_ms = models.FloatField(default=0.0)
    stage_timings_ms = models.JSONField(default=dict, blank=True)
    ram_rss_mb = models.FloatField(default=0.0)
    ram_delta_mb = models.FloatField(default=0.0)
    cpu_percent = models.FloatField(default=0.0)
    cache_hit = models.BooleanField(default=False)
    canonical_filter_used = models.BooleanField(default=False)
    canonical_fallback_used = models.BooleanField(default=False)
    candidates_count = models.IntegerField(default=0)
    fecha_creacion = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "intelligence_matching_run_metrics"
        ordering = ["-fecha_creacion"]
        indexes = [
            models.Index(fields=["strategy", "-fecha_creacion"], name="idx_run_metric_strat_fecha"),
        ]