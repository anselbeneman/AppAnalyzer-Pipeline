from celery import Celery

from .config import settings

celery_app = Celery(
    "worker_system",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks"],
)

celery_app.conf.update(
    task_routes={"analysis.score_application": {"queue": "analysis"}},
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 1800},
    result_backend_transport_options={"visibility_timeout": 1800},
    task_soft_time_limit=240,
    task_time_limit=300,
)
