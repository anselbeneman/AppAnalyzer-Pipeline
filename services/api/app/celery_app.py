from celery import Celery

from .config import settings

celery_app = Celery(
    "worker_system",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks"],
)

celery_app.conf.task_routes = {
    "analysis.score_application": {"queue": "analysis"},
}
