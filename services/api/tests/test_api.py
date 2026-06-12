import logging

from fastapi.testclient import TestClient

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import AnalysisTask, Application
from app.tasks import analyze_text, score_application


def setup_function():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def auth_headers():
    return {"x-internal-secret": settings.internal_api_secret}


def test_health_check():
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert response.headers["x-request-id"]


def test_request_id_header_is_preserved():
    client = TestClient(app)
    response = client.get("/health", headers={"x-request-id": "req-fastapi-123"})

    assert response.status_code == 200
    assert response.headers["x-request-id"] == "req-fastapi-123"


def test_request_log_includes_trace_context():
    records = []
    handler = logging.Handler()
    handler.emit = records.append
    logger = logging.getLogger("app.requests")
    logger.addHandler(handler)
    client = TestClient(app)
    try:
        response = client.get("/health", headers={"x-request-id": "req-fastapi-log-123"})
    finally:
        logger.removeHandler(handler)

    assert response.status_code == 200
    record = next(record for record in records if record.name == "app.requests")
    assert record.message == "request_completed"
    assert record.request_id == "req-fastapi-log-123"
    assert record.method == "GET"
    assert record.path == "/health"
    assert record.status_code == 200


def test_analyze_requires_internal_secret():
    client = TestClient(app)
    response = client.post(
        "/analyze",
        json={
            "company": "Example Studio",
            "role": "Backend Developer",
            "description": "Python FastAPI",
            "resumeText": "Node TypeScript",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["request_id"]
    assert response.json()["error"]["message"] == "Invalid internal secret"


def test_analyze_rejects_blank_payload_fields():
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": " ",
            "role": "Backend Developer",
            "description": "Python FastAPI",
            "resumeText": "Node TypeScript",
        },
    )

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def test_analyze_creates_persistent_task_when_broker_is_unavailable(monkeypatch):
    def fail_publish(_task_id):
        raise RuntimeError("redis unavailable")

    monkeypatch.setattr(score_application, "delay", fail_publish)
    client = TestClient(app)

    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Backend Developer",
            "description": "Python FastAPI Redis Celery PostgreSQL",
            "resumeText": "Node TypeScript React Docker",
        },
    )

    assert response.status_code == 202
    payload = response.json()
    assert payload["status"] == "queued"
    assert payload["idempotent_replay"] is False

    db = SessionLocal()
    try:
        task = db.get(AnalysisTask, payload["task_id"])
        assert task is not None
        assert task.broker_error == "redis unavailable"
        assert task.attempt_count == 1
    finally:
        db.close()


def test_analyze_is_idempotent_for_repeated_application_key(monkeypatch):
    monkeypatch.setattr(score_application, "delay", lambda _task_id: None)
    client = TestClient(app)
    payload = {
        "company": "Example Studio",
        "role": "Backend Developer",
        "description": "Python FastAPI Redis Celery PostgreSQL",
        "resumeText": "Node TypeScript React Docker",
        "idempotencyKey": "application-key-001",
    }

    first_response = client.post("/analyze", headers=auth_headers(), json=payload)
    second_response = client.post("/analyze", headers=auth_headers(), json=payload)
    first = first_response.json()
    second = second_response.json()

    assert first_response.status_code == 202
    assert second_response.status_code == 202
    assert first["idempotent_replay"] is False
    assert second["idempotent_replay"] is True
    assert second["application_id"] == first["application_id"]
    assert second["task_id"] == first["task_id"]

    db = SessionLocal()
    try:
        assert db.query(Application).count() == 1
        assert db.query(AnalysisTask).count() == 1
    finally:
        db.close()


def test_analysis_pipeline_end_to_end_with_idempotency_and_metrics(monkeypatch):
    monkeypatch.setattr(score_application, "delay", lambda _task_id: None)
    client = TestClient(app)
    payload = {
        "company": "Workflow Labs",
        "role": "Full-Stack Backend Developer",
        "description": "React Node TypeScript Python FastAPI Redis Celery PostgreSQL Docker",
        "resumeText": "Built Django FastAPI Node TypeScript PostgreSQL Redis Celery Docker systems",
        "idempotencyKey": "workflow-key-001",
    }

    create_response = client.post("/analyze", headers=auth_headers(), json=payload)
    created = create_response.json()
    task_id = created["task_id"]
    queued_response = client.get(f"/tasks/{task_id}", headers=auth_headers())

    score_application(task_id)

    completed_response = client.get(f"/tasks/{task_id}", headers=auth_headers())
    replay_response = client.post("/analyze", headers=auth_headers(), json=payload)
    metrics_response = client.get("/metrics", headers=auth_headers())
    retry_response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())

    assert create_response.status_code == 202
    assert created["idempotent_replay"] is False
    assert queued_response.json()["status"] == "queued"
    assert completed_response.json()["status"] == "completed"
    assert completed_response.json()["attempt_count"] == 1
    assert completed_response.json()["score"] == 100
    assert replay_response.json()["idempotent_replay"] is True
    assert replay_response.json()["task_id"] == task_id
    assert metrics_response.json()["completed_task_count"] == 1
    assert metrics_response.json()["total_attempts"] == 1
    assert retry_response.status_code == 409


def test_get_task_returns_404_for_missing_task():
    client = TestClient(app)
    response = client.get("/tasks/9999", headers=auth_headers())

    assert response.status_code == 404


def test_metrics_report_pipeline_state(monkeypatch):
    monkeypatch.setattr(score_application, "delay", lambda _task_id: None)
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Full-Stack Developer",
            "description": "React Node TypeScript Python FastAPI Redis Celery PostgreSQL Docker",
            "resumeText": "Built backend systems with Django and PostgreSQL",
        },
    )
    task_id = response.json()["task_id"]
    score_application(task_id)

    metrics_response = client.get("/metrics", headers=auth_headers())
    payload = metrics_response.json()

    assert metrics_response.status_code == 200
    assert payload["applications_total"] == 1
    assert payload["tasks_total"] == 1
    assert payload["tasks_by_status"] == {"completed": 1}
    assert payload["broker_error_count"] == 0
    assert payload["pending_task_count"] == 0
    assert payload["completed_task_count"] == 1
    assert payload["average_score"] >= 80
    assert payload["total_attempts"] == 1


def test_retry_requeues_failed_publish(monkeypatch):
    def fail_publish(_task_id):
        raise RuntimeError("redis unavailable")

    monkeypatch.setattr(score_application, "delay", fail_publish)
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Backend Developer",
            "description": "Python FastAPI Redis Celery PostgreSQL",
            "resumeText": "Node TypeScript React Docker",
        },
    )
    task_id = response.json()["task_id"]

    published = []
    monkeypatch.setattr(score_application, "delay", lambda task_id: published.append(task_id))

    retry_response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())
    payload = retry_response.json()

    assert retry_response.status_code == 200
    assert payload["status"] == "queued"
    assert payload["attempt_count"] == 2
    assert payload["broker_error"] is None
    assert published == [task_id]


def test_retry_keeps_task_when_broker_is_still_unavailable(monkeypatch):
    def fail_publish(_task_id):
        raise RuntimeError("redis still unavailable")

    monkeypatch.setattr(score_application, "delay", fail_publish)
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Backend Developer",
            "description": "Python FastAPI Redis Celery PostgreSQL",
            "resumeText": "Node TypeScript React Docker",
        },
    )
    task_id = response.json()["task_id"]

    retry_response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())
    payload = retry_response.json()

    assert retry_response.status_code == 200
    assert payload["status"] == "queued"
    assert payload["attempt_count"] == 2
    assert payload["broker_error"] == "redis still unavailable"


def test_completed_task_cannot_be_retried(monkeypatch):
    monkeypatch.setattr(score_application, "delay", lambda _task_id: None)
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Full-Stack Developer",
            "description": "React Node TypeScript Python FastAPI Redis Celery PostgreSQL Docker",
            "resumeText": "Built backend systems with Django and PostgreSQL",
        },
    )
    task_id = response.json()["task_id"]
    score_application(task_id)

    retry_response = client.post(f"/tasks/{task_id}/retry", headers=auth_headers())

    assert retry_response.status_code == 409


def test_worker_scores_application(monkeypatch):
    monkeypatch.setattr(score_application, "delay", lambda _task_id: None)
    client = TestClient(app)
    response = client.post(
        "/analyze",
        headers=auth_headers(),
        json={
            "company": "Example Studio",
            "role": "Full-Stack Developer",
            "description": "React Node TypeScript Python FastAPI Redis Celery PostgreSQL Docker",
            "resumeText": "Built backend systems with Django and PostgreSQL",
        },
    )
    task_id = response.json()["task_id"]

    score_application(task_id)

    task_response = client.get(f"/tasks/{task_id}", headers=auth_headers())
    payload = task_response.json()

    assert task_response.status_code == 200
    assert payload["status"] == "completed"
    assert payload["attempt_count"] == 1
    assert payload["score"] >= 80
    assert "fastapi" in payload["matched_keywords"]


def test_analyze_text_is_deterministic():
    score, matched, summary = analyze_text("React Python Redis", "Node TypeScript")

    assert score == 50
    assert matched == ["react", "node", "typescript", "python", "redis"]
    assert summary == "Matched 5 of 10 backend/full-stack keywords."
