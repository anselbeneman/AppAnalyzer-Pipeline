import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_, update
from celery.exceptions import Retry

from .celery_app import celery_app
from .database import SessionLocal
from .models import AnalysisTask

logger = logging.getLogger(__name__)
STALE_PROCESSING_SECONDS = 300

KEYWORDS = [
    "react", "node", "typescript", "python", "django",
    "fastapi", "postgresql", "redis", "celery", "docker",
]


def analyze_text(description: str, resume_text: str) -> tuple[int, list[str], str]:
    text = f"{description} {resume_text}".lower()
    matched = [keyword for keyword in KEYWORDS if keyword in text]
    score = min(100, round((len(matched) / len(KEYWORDS)) * 100))
    summary = f"Matched {len(matched)} of {len(KEYWORDS)} backend/full-stack keywords."
    return score, matched, summary


@celery_app.task(name="analysis.score_application", bind=True, acks_late=True, reject_on_worker_lost=True)
def score_application(self, task_id: int):
    db = SessionLocal()
    try:
        # Claim queued work, or reclaim processing work whose worker lease expired.
        # The compare-and-set makes duplicate deliveries safe under concurrency.
        stale_before = datetime.now(timezone.utc) - timedelta(seconds=STALE_PROCESSING_SECONDS)
        claimed = db.execute(
            update(AnalysisTask)
            .where(
                AnalysisTask.id == task_id,
                or_(
                    AnalysisTask.status == "queued",
                    (AnalysisTask.status == "processing") & (AnalysisTask.updated_at < stale_before),
                ),
            )
            .values(
                status="processing",
                attempt_count=AnalysisTask.attempt_count + 1,
                updated_at=datetime.now(timezone.utc),
            )
        )
        db.commit()
        if claimed.rowcount != 1:
            current = db.get(AnalysisTask, task_id)
            if current is not None and current.status == "processing":
                # Do not acknowledge a redelivered message while another worker
                # may still own the task. Retry after the processing lease so a
                # lost worker can be recovered without concurrent execution.
                if self.request.retries < 10:
                    raise self.retry(countdown=STALE_PROCESSING_SECONDS + 5, max_retries=10)
                current.status = "failed"
                current.summary = "Task could not recover from an expired worker lease."
                db.commit()
                return {"status": "failed", "task_id": task_id}
            return {
                "status": "missing" if current is None else "duplicate",
                "task_id": task_id,
                "current_status": None if current is None else current.status,
            }

        task = db.get(AnalysisTask, task_id)
        score, matched, summary = analyze_text(task.application.description, task.application.resume_text)
        task.status = "completed"
        task.score = score
        task.matched_keywords = matched
        task.summary = summary
        task.broker_error = None
        db.commit()
        return {"status": "completed", "task_id": task_id, "score": score}
    except Retry:
        # Celery retry is control flow, not a worker failure; preserve the
        # processing lease so the delayed delivery can reclaim it later.
        raise
    except Exception:
        db.rollback()
        logger.exception("analysis_worker_failed", extra={"task_id": task_id})
        db.execute(
            update(AnalysisTask)
            .where(AnalysisTask.id == task_id, AnalysisTask.status == "processing")
            .values(status="failed", summary="Worker failed while processing the analysis task.")
        )
        db.commit()
        raise
    finally:
        db.close()
