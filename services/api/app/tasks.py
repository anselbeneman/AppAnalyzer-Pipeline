from .celery_app import celery_app
from .database import SessionLocal
from .models import AnalysisTask

KEYWORDS = [
    "react",
    "node",
    "typescript",
    "python",
    "django",
    "fastapi",
    "postgresql",
    "redis",
    "celery",
    "docker",
]


def analyze_text(description: str, resume_text: str) -> tuple[int, list[str], str]:
    text = f"{description} {resume_text}".lower()
    matched = [keyword for keyword in KEYWORDS if keyword in text]
    score = min(100, round((len(matched) / len(KEYWORDS)) * 100))
    summary = f"Matched {len(matched)} of {len(KEYWORDS)} backend/full-stack keywords."
    return score, matched, summary


@celery_app.task(name="analysis.score_application")
def score_application(task_id: int):
    db = SessionLocal()
    try:
        task = db.get(AnalysisTask, task_id)
        if task is None:
            return {"status": "missing", "task_id": task_id}

        task.status = "processing"
        db.commit()
        db.refresh(task)

        score, matched, summary = analyze_text(task.application.description, task.application.resume_text)
        task.status = "completed"
        task.score = score
        task.matched_keywords = matched
        task.summary = summary
        task.broker_error = None
        db.commit()
        return {"status": "completed", "task_id": task_id, "score": score}
    except Exception as exc:
        if "task" in locals() and task is not None:
            task.status = "failed"
            task.summary = "Worker failed while processing the analysis task."
            task.broker_error = str(exc)
            db.commit()
        raise
    finally:
        db.close()
