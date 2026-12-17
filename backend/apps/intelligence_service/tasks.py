# backend/apps/intelligence_service/tasks.py
import logging
from typing import List, Dict, Any
from celery import shared_task
from .factories import IntelligenceFactory
from .services.session_service import MatchingSessionService
from .models import MatchingSession, SessionStatus

logger = logging.getLogger(__name__)


@shared_task(name="intelligence.process_bom_session_async")
def process_bom_session_async(session_id: int, parsed_items: List[Dict[str, Any]]) -> None:
    orchestrator = IntelligenceFactory.build_orchestrator()
    session_service = MatchingSessionService(orchestrator)

    try:
        session = MatchingSession.objects.get(id=session_id)
        session_service.populate_existing_session(session=session, parsed_items=parsed_items)
        session.estado = SessionStatus.READY_FOR_REVIEW
        session.save(update_fields=["estado"])
    except Exception as exc:
        logger.exception("Fallo procesando sesión BOM asíncrona %s", session_id)
        MatchingSession.objects.filter(id=session_id).update(
            estado=SessionStatus.FAILED,
            error_detalle=str(exc),
        )