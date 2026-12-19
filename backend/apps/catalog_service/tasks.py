# backend/apps/catalog_service/tasks.py
import logging
from celery import shared_task
from django.core.cache import cache
from .models import Material, MaterialStatus
from .services import _build_embedding_text, EMBEDDING_BATCH_SIZE, CATALOG_CACHE_VERSION_KEY
from ml_services.factory import MLServiceFactory

logger = logging.getLogger(__name__)
EMBEDDING_JOB_LOCK_KEY = "marcus:catalog_embedding_job_running"
EMBEDDING_LOCK_TTL = 60 * 30  # 30 minutos de seguridad


@shared_task(name="catalog.compute_missing_embeddings_async")
def compute_missing_embeddings_async() -> dict:
    """Calcula en segundo plano los embeddings faltantes del catálogo maestro."""
    # Si ya hay un job corriendo, no duplicar trabajo
    if not cache.add(EMBEDDING_JOB_LOCK_KEY, True, timeout=EMBEDDING_LOCK_TTL):
        return {"status": "already_running"}

    embedding_service = MLServiceFactory().build_embedding_service()
    processed_total = 0

    try:
        while True:
            pending_qs = list(
                Material.objects.filter(embedding__isnull=True)
                .exclude(estado=MaterialStatus.DEPRECATED)
                .order_by("id")[:EMBEDDING_BATCH_SIZE]
            )
            if not pending_qs:
                break

            texts = [
                _build_embedding_text(
                    m.texto_normalizado or m.texto_breve,
                    m.texto_largo,
                    m.atributos or {},
                )
                for m in pending_qs
            ]

            vectors = embedding_service.get_embeddings_batch(texts)

            to_update = []
            for mat, vec in zip(pending_qs, vectors):
                # Solo guardar vectores reales (no fallbacks constantes [0.01, 0.01, ...])
                if vec and len(vec) == 1024 and len(set(vec[:16])) > 1:
                    mat.embedding = vec
                    to_update.append(mat)

            if to_update:
                Material.objects.bulk_update(to_update, ["embedding"], batch_size=EMBEDDING_BATCH_SIZE)
                processed_total += len(to_update)
            else:
                # Si el servicio ML devolvió puro fallback/error, detener para no entrar en bucle infinito
                logger.warning("tei_embeddings no devolvió vectores válidos; se detiene el job.")
                break

        if processed_total > 0:
            try:
                current = cache.get(CATALOG_CACHE_VERSION_KEY)
                new_version = (int(current) + 1) if current is not None else 2
                cache.set(CATALOG_CACHE_VERSION_KEY, new_version, timeout=None)
            except Exception:
                pass

        return {"status": "completed", "processed": processed_total}
    finally:
        cache.delete(EMBEDDING_JOB_LOCK_KEY)