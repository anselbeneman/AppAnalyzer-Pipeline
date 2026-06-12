from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import AnalysisTask, Application
from app.schemas import AnalyzeRequest, AnalyzeResponse, MetricsResponse, TaskResponse
from app.tasks import score_application


def task_response(task: AnalysisTask) -> TaskResponse:
    return TaskResponse(
        id=task.id,
        application_id=task.application_id,
        status=task.status,
        attempt_count=task.attempt_count,
        score=task.score,
        matched_keywords=task.matched_keywords or [],
        summary=task.summary,
        broker_error=task.broker_error,
    )


def enqueue_score_task(task: AnalysisTask, db: Session) -> None:
    task.status = "queued"
    task.broker_error = None
    task.attempt_count += 1
    db.commit()
    db.refresh(task)

    try:
        score_application.delay(task.id)
    except Exception as exc:
        task.broker_error = str(exc)
        db.commit()
        db.refresh(task)


def create_analysis(payload: AnalyzeRequest, db: Session) -> AnalyzeResponse:
    if payload.idempotencyKey:
        existing_application = (
            db.query(Application).filter(Application.idempotency_key == payload.idempotencyKey).first()
        )
        if existing_application is not None:
            latest_task = (
                db.query(AnalysisTask)
                .filter(AnalysisTask.application_id == existing_application.id)
                .order_by(AnalysisTask.id.desc())
                .first()
            )
            if latest_task is not None:
                return AnalyzeResponse(
                    application_id=existing_application.id,
                    task_id=latest_task.id,
                    status=latest_task.status,
                    idempotent_replay=True,
                )

    application = Application(
        idempotency_key=payload.idempotencyKey,
        company=payload.company,
        role=payload.role,
        description=payload.description,
        resume_text=payload.resumeText,
    )
    db.add(application)
    db.flush()

    task = AnalysisTask(application_id=application.id, status="queued", matched_keywords=[])
    db.add(task)
    db.commit()
    db.refresh(task)

    enqueue_score_task(task, db)

    return AnalyzeResponse(application_id=application.id, task_id=task.id, status=task.status)


def retry_analysis_task(task: AnalysisTask, db: Session) -> TaskResponse:
    task.score = None
    task.matched_keywords = []
    task.summary = None
    enqueue_score_task(task, db)

    return task_response(task)


def pipeline_metrics(db: Session) -> MetricsResponse:
    status_rows = db.query(AnalysisTask.status, func.count(AnalysisTask.id)).group_by(AnalysisTask.status).all()
    tasks_by_status = {status: count for status, count in status_rows}
    average_score = db.query(func.avg(AnalysisTask.score)).filter(AnalysisTask.status == "completed").scalar()
    total_attempts = db.query(func.sum(AnalysisTask.attempt_count)).scalar() or 0

    return MetricsResponse(
        applications_total=db.query(func.count(Application.id)).scalar() or 0,
        tasks_total=db.query(func.count(AnalysisTask.id)).scalar() or 0,
        tasks_by_status=tasks_by_status,
        broker_error_count=db.query(func.count(AnalysisTask.id)).filter(AnalysisTask.broker_error.is_not(None)).scalar() or 0,
        pending_task_count=db.query(func.count(AnalysisTask.id)).filter(AnalysisTask.status.in_(["queued", "processing"])).scalar() or 0,
        completed_task_count=tasks_by_status.get("completed", 0),
        average_score=round(float(average_score), 2) if average_score is not None else None,
        total_attempts=total_attempts,
    )
