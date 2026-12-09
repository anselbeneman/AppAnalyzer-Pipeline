import logging

from sqlalchemy import update

from .celery_app import celery_app
from .database import SessionLocal
from .models import AnalysisTask

logger = logging.getLogger(__name__)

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
        # Atomic compare-and-set prevents concurrent duplicate deliveries from
        # both processing a task or overwriting a completed result.
        claimed = db.execute(
            update(AnalysisTask)
            .where(AnalysisTask.id == task_id, AnalysisTask.status == "queued")
            .values(status="processing", attempt_count=AnalysisTask.attempt_count + 1)
        )
        db.commit()
        if claimed.rowcount != 1:
            current = db.get(AnalysisTask, task_id)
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
    except Exception:
        db.rollback()
        logger.exception("analysis_worker_failed", extra={"task_id": task_id})
        # Persist a safe failure marker; never expose raw exception strings that
        # can include SQL, connection URLs, or credentials.
        db.execute(
            update(AnalysisTask)
            .where(AnalysisTask.id == task_id, AnalysisTask.status == "processing")
            .values(status="failed", summary="Worker failed while processing the analysis task.")
        )
        db.commit()
        raise
    finally:
        db.close()
