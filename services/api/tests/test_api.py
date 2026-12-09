import logging

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import AnalysisTask, OutboxEvent
from app.outbox import dispatch_batch
from app.tasks import analyze_text, score_application


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def auth_headers():
    return {"x-internal-secret": settings.internal_api_secret}


def create_payload(**overrides):
    payload = {
        "company": "Example Studio",
        "role": "Backend Developer",
        "description": "Python FastAPI Redis Celery PostgreSQL",
        "resumeText": "Node TypeScript React Docker",
        "idempotencyKey": "application-key-001",
    }
    payload.update(overrides)
    return payload


def create_task(client, **overrides):
    response = client.post("/analyze", headers=auth_headers(), json=create_payload(**overrides))
    assert response.status_code == 202
    return response.json()["task_id"]


def test_health_check():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert response.headers["x-request-id"]


def test_request_id_header_is_preserved():
    response = TestClient(app).get("/health", headers={"x-request-id": "req-fastapi-123"})
    assert response.headers["x-request-id"] == "req-fastapi-123"


def test_request_log_includes_trace_context():
    records = []
    handler = logging.Handler()
    handler.emit = records.append
    logger = logging.getLogger("app.requests")
    logger.addHandler(handler)
    try:
        response = TestClient(app).get("/health", headers={"x-request-id": "req-log-123"})
    finally:
        logger.removeHandler(handler)
    record = next(record for record in records if record.name == "app.requests")
    assert response.status_code == 200
    assert record.request_id == "req-log-123"


def test_internal_secret_required():
    response = TestClient(app).post("/analyze", json=create_payload())
    assert response.status_code == 401


def test_blank_payload_rejected():
    response = TestClient(app).post("/analyze", headers=auth_headers(), json=create_payload(company=" "))
    assert response.status_code == 422


def test_analysis_and_outbox_are_committed_atomically():
    client = TestClient(app)
    task_id = create_task(client)
    db = SessionLocal()
    try:
        task = db.get(AnalysisTask, task_id)
        event = db.scalars(select(OutboxEvent).where(OutboxEvent.task_id == task_id)).one()
        assert task.status == "queued"
        assert task.attempt_count == 0
        assert event.status == "pending"
        assert event.event_type == "analysis.score"
    finally:
        db.close()


def test_idempotency_replays_same_payload():
    client = TestClient(app)
    first = client.post("/analyze", headers=auth_headers(), json=create_payload()).json()
    second = client.post("/analyze", headers=auth_headers(), json=create_payload()).json()
    assert first["task_id"] == second["task_id"]
    assert second["idempotent_replay"] is True


def test_idempotency_key_reuse_with_different_payload_conflicts():
    client = TestClient(app)
    create_task(client)
    response = client.post("/analyze", headers=auth_headers(), json=create_payload(company="Different company"))
    assert response.status_code == 409


def test_worker_completes_and_duplicate_delivery_is_noop():
    client = TestClient(app)
    task_id = create_task(client)
    first = score_application(task_id)
    second = score_application(task_id)
    task_response = client.get(f"/tasks/{task_id}", headers=auth_headers()).json()
    assert first["status"] == "completed"
    assert second["status"] == "duplicate"
    assert task_response["status"] == "completed"
    assert task_response["attempt_count"] == 1
    assert task_response["score"] == 100


def test_dispatcher_publishes_outbox_event(monkeypatch):
    client = TestClient(app)
    task_id = create_task(client)
    sent = []
    monkeypatch.setattr(score_application, "apply_async", lambda **kwargs: sent.append(kwargs))
    assert dispatch_batch() == 1
    assert sent[0]["args"] == [task_id]
    db = SessionLocal()
    try:
        event = db.scalars(select(OutboxEvent).where(OutboxEvent.task_id == task_id)).one()
        assert event.status == "published"
    finally:
        db.close()


def test_dispatcher_retries_broker_failure_without_losing_event(monkeypatch):
    client = TestClient(app)
    task_id = create_task(client)

    def fail_publish(**_kwargs):
        raise RuntimeError("broker unavailable")

    monkeypatch.setattr(score_application, "apply_async", fail_publish)
    assert dispatch_batch() == 0
    db = SessionLocal()
    try:
        event = db.scalars(select(OutboxEvent).where(OutboxEvent.task_id == task_id)).one()
        assert event.status == "pending"
        assert event.attempts == 1
        assert event.last_error == "Broker publish failed; see dispatcher logs."
    finally:
        db.close()


def test_failed_task_can_be_retried_and_creates_new_outbox_event():
    client = TestClient(app)
    task_id = create_task(client)
    db = SessionLocal()
    try:
        task = db.get(AnalysisTask, task_id)
        task.status = "failed"
        db.commit()
    finally:
        db.close()

    response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())
    assert response.status_code == 200
    assert response.json()["status"] == "queued"
    db = SessionLocal()
    try:
        events = db.scalars(select(OutboxEvent).where(OutboxEvent.task_id == task_id)).all()
        assert len(events) == 2
        assert events[-1].status == "pending"
    finally:
        db.close()


def test_completed_task_cannot_be_retried():
    client = TestClient(app)
    task_id = create_task(client)
    score_application(task_id)
    response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())
    assert response.status_code == 409


def test_missing_task_returns_404():
    response = TestClient(app).get("/tasks/9999", headers=auth_headers())
    assert response.status_code == 404


def test_metrics_report_state():
    client = TestClient(app)
    task_id = create_task(client)
    score_application(task_id)
    payload = client.get("/metrics", headers=auth_headers()).json()
    assert payload["applications_total"] == 1
    assert payload["tasks_total"] == 1
    assert payload["completed_task_count"] == 1
    assert payload["total_attempts"] == 1


def test_analyze_text_is_deterministic():
    score, matched, summary = analyze_text("React Python Redis", "Node TypeScript")
    assert score == 50
    assert matched == ["react", "node", "typescript", "python", "redis"]
    assert summary == "Matched 5 of 10 backend/full-stack keywords."
