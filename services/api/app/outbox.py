"""Transactional outbox publisher.

The database is the source of truth. Publishing is at-least-once: workers must
be idempotent because a crash after broker publish can cause a duplicate send.
"""
import logging
import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update

from app.database import SessionLocal
from app.models import OutboxEvent
from app.tasks import score_application

logger = logging.getLogger(__name__)
LEASE_SECONDS = 60
MAX_BACKOFF_SECONDS = 300


def dispatch_batch(batch_size: int = 50) -> int:
    """Publish a batch of due events and return the number successfully sent."""
    now = datetime.now(timezone.utc)
    db = SessionLocal()
    try:
        # Recover claims left behind by a crashed dispatcher.
        db.execute(
            update(OutboxEvent)
            .where(
                OutboxEvent.status == "processing",
                OutboxEvent.updated_at < now - timedelta(seconds=LEASE_SECONDS),
            )
            .values(status="pending")
        )
        events = db.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.status == "pending", OutboxEvent.available_at <= now)
            .order_by(OutboxEvent.id)
            .with_for_update(skip_locked=True)
            .limit(batch_size)
        ).all()
        for event in events:
            event.status = "processing"
        db.commit()
    except Exception:
        db.rollback()
        logger.exception("outbox_claim_failed")
        raise
    finally:
        db.close()

    published = 0
    for event_id in [event.id for event in events]:
        db = SessionLocal()
        try:
            event = db.get(OutboxEvent, event_id)
            if event is None or event.status != "processing":
                continue
            task_id = event.task_id
            try:
                # Stable broker task id makes broker-side deduplication possible
                # where supported; the worker also guards DB state transitions.
                score_application.apply_async(args=[task_id], task_id=f"analysis-outbox-{event_id}")
                event.status = "published"
                event.last_error = None
                event.attempts += 1
                db.commit()
                published += 1
            except Exception:
                db.rollback()
                event = db.get(OutboxEvent, event_id)
                if event is not None:
                    event.attempts += 1
                    delay = min(2 ** min(event.attempts, 8), MAX_BACKOFF_SECONDS)
                    event.available_at = datetime.now(timezone.utc) + timedelta(seconds=delay)
                    event.status = "pending"
                    # Avoid persisting exception strings that may contain URLs or credentials.
                    event.last_error = "Broker publish failed; see dispatcher logs."
                    db.commit()
                logger.exception("outbox_publish_failed", extra={"outbox_event_id": event_id})
        finally:
            db.close()
    return published


def run_dispatcher(poll_seconds: float = 1.0) -> None:
    while True:
        try:
            sent = dispatch_batch()
            if sent == 0:
                time.sleep(poll_seconds)
        except Exception:
            time.sleep(min(poll_seconds * 5, 10))
