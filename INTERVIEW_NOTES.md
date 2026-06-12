# Node + FastAPI Worker System - Interview Notes

## Short Story

I built a multi-service full-stack system where a Next.js/Node gateway accepts application analysis requests, calls a Python FastAPI backend, persists jobs in PostgreSQL and delegates scoring work to Celery through Redis. My role was end-to-end owner: frontend, Node API routes, Python service, async worker design, migrations, persistence, retry behavior, metrics, logging, tests, Docker setup and CI.

## What I Owned

- Next.js UI for submitting job/resume text and viewing task results.
- Node API gateway routes for create, read, retry and metrics.
- FastAPI service with internal-secret protection and request validation.
- SQLAlchemy models for applications and analysis tasks.
- Alembic migrations for production schema management.
- Idempotent create flow to avoid duplicate work during client retries.
- Celery worker for async scoring and keyword matching.
- Redis broker integration.
- PostgreSQL-ready persistence with SQLite for local tests.
- Retry flow for broker/worker failures.
- Attempt counting and metrics for retry visibility.
- Metrics endpoint for pipeline state.
- Request ID propagation between the Node gateway and FastAPI backend.
- Structured FastAPI request logging.
- Timeout handling for backend calls from Node.
- Consistent FastAPI error responses with request IDs.
- Gateway error mapping that preserves backend status and metadata.
- pytest and Vitest coverage plus GitHub Actions CI.

## Trade-Offs

- HTTP between Node and FastAPI keeps service boundaries clear and easy to debug.
- Celery/Redis adds operational complexity, but it prevents heavy analysis work from blocking user-facing requests.
- PostgreSQL is the source of truth; Redis is treated as transport. If Redis fails, the job stays in the database and can be retried.
- I used idempotency keys on create requests because network retries can otherwise create duplicate jobs.
- I added Alembic instead of relying on `create_all` because production systems need repeatable schema changes.
- The internal secret is intentionally simple for a portfolio version; production would use stronger service identity and network controls.

## Reliability And Failure Handling

- The backend writes the application and task rows before publishing to Celery.
- If broker publishing fails, the task remains `queued` with `broker_error`.
- Each enqueue or retry increments `attempt_count`, including failed broker publishes.
- Repeated create requests with the same idempotency key return the original task instead of creating duplicates.
- `POST /tasks/{id}/retry` clears stale output and requeues unfinished work.
- Completed tasks return `409` on retry to prevent accidental duplicate processing.
- `/metrics` exposes task counts, broker errors, pending work and average score.
- `X-Request-ID` makes gateway/backend requests traceable.
- Structured FastAPI logs make request ID, status and latency visible without opening the database.
- The Node gateway uses `PYTHON_API_TIMEOUT_MS` to fail fast when the Python service is unavailable.
- Backend errors are parsed into typed Node errors so the gateway does not hide all failures behind a generic `502`.
- CI verifies Alembic, pytest, Vitest, TypeScript and production build.

## Demo Path

1. Open the Next.js analyzer UI.
2. Submit a job description and resume text.
3. Show the created task and result fields.
4. Refresh metrics to show pipeline state.
5. Submit the same request with the same idempotency key and show `idempotentReplay`.
6. Stop Redis or simulate broker failure in tests.
7. Retry the task and show that the job was not lost and `attemptCount` increased.

## Strong Answer Line

The impact was designing a backend pipeline that accepts work reliably, avoids duplicate jobs during retries, decouples slow processing from the user request and exposes retry plus metrics so failures are visible and recoverable.
