from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import require_internal_secret
from app.database import get_db
from app.models import AnalysisTask
from app.schemas import AnalyzeRequest, AnalyzeResponse, TaskResponse
from app.services.analysis import create_analysis, retry_analysis_task, task_response

router = APIRouter(dependencies=[Depends(require_internal_secret)])


@router.post("/analyze", response_model=AnalyzeResponse, status_code=202)
def analyze(payload: AnalyzeRequest, db: Session = Depends(get_db)):
    return create_analysis(payload, db)


@router.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(AnalysisTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    return task_response(task)


@router.post("/tasks/{task_id}/retry", response_model=TaskResponse)
def retry_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(AnalysisTask, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status == "completed":
        raise HTTPException(status_code=409, detail="Completed tasks cannot be retried")

    return retry_analysis_task(task, db)
