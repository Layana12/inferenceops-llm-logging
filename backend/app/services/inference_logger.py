import logging
from sqlalchemy.orm import Session

from app import models
from app.schemas import InferenceLogIn
from app.services.redaction import redact_text

logger = logging.getLogger(__name__)


def store_inference_log(db: Session, payload: InferenceLogIn) -> models.InferenceLog:
    log = models.InferenceLog(
        conversation_id=payload.conversation_id,
        provider=payload.provider,
        model=payload.model,
        status=payload.status,
        latency_ms=payload.latency_ms,
        input_preview=redact_text(payload.input_preview),
        output_preview=redact_text(payload.output_preview),
        prompt_tokens=payload.prompt_tokens,
        completion_tokens=payload.completion_tokens,
        total_tokens=payload.total_tokens,
        error_message=redact_text(payload.error_message),
        started_at=payload.started_at,
        completed_at=payload.completed_at,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    db.add(models.InferenceEvent(inference_log_id=log.id, event_type=f"llm.{payload.status}", payload=payload.model_dump(mode="json")))
    db.commit()
    return log


def best_effort_log(db: Session, payload: InferenceLogIn) -> None:
    try:
        store_inference_log(db, payload)
    except Exception:
        db.rollback()
        logger.exception("failed to persist inference log")
