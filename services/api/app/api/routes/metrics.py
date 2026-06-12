from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_internal_secret
from app.database import get_db
from app.schemas import MetricsResponse
from app.services.analysis import pipeline_metrics

router = APIRouter(dependencies=[Depends(require_internal_secret)])


@router.get("/metrics", response_model=MetricsResponse)
def metrics(db: Session = Depends(get_db)):
    return pipeline_metrics(db)
