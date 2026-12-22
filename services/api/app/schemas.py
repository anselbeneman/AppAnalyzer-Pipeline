from pydantic import BaseModel, Field, field_validator


class AnalyzeRequest(BaseModel):
    company: str = Field(min_length=1, max_length=180)
    role: str = Field(min_length=1, max_length=180)
    description: str = Field(min_length=1, max_length=20000)
    resumeText: str = Field(min_length=1, max_length=100000)
    idempotencyKey: str | None = Field(default=None, max_length=128)

    @field_validator("company", "role", "description", "resumeText")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("value cannot be blank")
        return stripped

    @field_validator("idempotencyKey")
    @classmethod
    def strip_optional_idempotency_key(cls, value: str | None) -> str | None:
        if value is None:
            return None

        stripped = value.strip()
        if not stripped:
            return None
        if len(stripped) < 8:
            raise ValueError("idempotencyKey must be at least 8 characters")
        return stripped


class AnalyzeResponse(BaseModel):
    application_id: int
    task_id: int
    status: str
    idempotent_replay: bool = False


class TaskResponse(BaseModel):
    id: int
    application_id: int
    status: str
    attempt_count: int
    score: int | None
    matched_keywords: list[str]
    summary: str | None
    broker_error: str | None = None


class MetricsResponse(BaseModel):
    applications_total: int
    tasks_total: int
    tasks_by_status: dict[str, int]
    broker_error_count: int
    pending_task_count: int
    completed_task_count: int
    average_score: float | None
    total_attempts: int
