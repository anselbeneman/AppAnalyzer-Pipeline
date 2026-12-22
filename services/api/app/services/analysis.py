import hashlib
import json

from fastapi import HTTPException
from sqlalchemy import func, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AnalysisTask, Application, OutboxEvent
from app.schemas import AnalyzeRequest, AnalyzeResponse, MetricsResponse, TaskResponse


def _request_hash(payload: AnalyzeRequest) -> str:
    canonical = json.dumps(
        {
            "company": payload.company,
            "role": payload.role,
            "description": payload.description,
            "resumeText": payload.resumeText,
        },
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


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


def _replay_or_conflict(application: Application, payload_hash: str, db: Session) -> AnalyzeResponse:
    if application.request_hash and application.request_hash != payload_hash:
        raise HTTPException(status_code=409, detail="Idempotency key was already used with a different payload")
    latest_task = (
        db.query(AnalysisTask)
        .filter(AnalysisTask.application_id == application.id)
        .order_by(AnalysisTask.id.desc())
        .first()
    )
    if latest_task is None:
        raise HTTPException(status_code=409, detail="Idempotency key exists without an analysis task")
    return AnalyzeResponse(
        application_id=application.id,
        task_id=latest_task.id,
        status=latest_task.status,
        idempotent_replay=True,
    )


def create_analysis(payload: AnalyzeRequest, db: Session) -> AnalyzeResponse:
    payload_hash = _request_hash(payload)
    if payload.idempotencyKey:
        existing = db.query(Application).filter(
            Application.idempotency_key == payload.idempotencyKey
        ).first()
        if existing is not None:
            return _replay_or_conflict(existing, payload_hash, db)

    application = Application(
        idempotency_key=payload.idempotencyKey,
        request_hash=payload_hash,
        company=payload.company,
        role=payload.role,
        description=payload.description,
        resume_text=payload.resumeText,
    )
    task = AnalysisTask(status="queued", attempt_count=0, matched_keywords=[])
    application.tasks.append(task)
    task.outbox_events.append(OutboxEvent(event_type="analysis.score", status="pending", attempts=0))
    db.add(application)
    try:
        # Application, task and publish intent commit atomically.
        db.commit()
    except IntegrityError:
        db.rollback()
        if payload.idempotencyKey:
            existing = db.query(Application).filter(
                Application.idempotency_key == payload.idempotencyKey
            ).first()
            if existing is not None:
                return _replay_or_conflict(existing, payload_hash, db)
        raise
    db.refresh(task)
    return AnalyzeResponse(application_id=application.id, task_id=task.id, status=task.status)


def retry_analysis_task(task: AnalysisTask, db: Session) -> TaskResponse:
    # Compare-and-set avoids creating multiple retry events when two requests
    # race to retry the same failed task.
    result = db.execute(
        update(AnalysisTask)
        .where(AnalysisTask.id == task.id, AnalysisTask.status == "failed")
        .values(
            status="queued",
            score=None,
            matched_keywords=[],
            summary=None,
            broker_error=None,
        )
    )
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="Only failed tasks can be retried")
    db.add(OutboxEvent(task_id=task.id, event_type="analysis.score", status="pending", attempts=0))
    db.commit()
    db.refresh(task)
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
        broker_error_count=db.query(func.count(OutboxEvent.id)).filter(
            OutboxEvent.status == "pending", OutboxEvent.attempts > 0
        ).scalar() or 0,
        pending_task_count=db.query(func.count(AnalysisTask.id)).filter(
            AnalysisTask.status.in_(["queued", "processing"])
        ).scalar() or 0,
        completed_task_count=tasks_by_status.get("completed", 0),
        average_score=round(float(average_score), 2) if average_score is not None else None,
        total_attempts=total_attempts,
    )
