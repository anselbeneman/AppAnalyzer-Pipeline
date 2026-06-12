# Node + FastAPI Worker System

Application analyzer that demonstrates a Node.js gateway communicating with a Python FastAPI backend and a Redis/Celery worker pipeline.

## Interview Story

I built a Node.js system that communicates with a Python FastAPI backend and uses Redis/Celery for asynchronous processing. Node owns the user-facing gateway and analyzer UI, FastAPI owns the analysis API and database writes, and Celery processes heavier scoring work without blocking the request.

## Architecture

```text
Next.js / Node API
  -> HTTP request to FastAPI
    -> PostgreSQL stores application + queued task
    -> Celery task is published through Redis
      -> Celery worker scores the application
      -> PostgreSQL stores score, matched keywords and summary
```

## Stack

- Next.js + Node.js + TypeScript
- FastAPI
- PostgreSQL
- Redis
- Celery
- SQLAlchemy
- Alembic
- Vitest
- pytest
- Docker Compose

## Features

- Usable analyzer UI for submitting an application and resume text.
- Node API gateway with request validation before calling Python.
- FastAPI service with internal-secret protection and payload validation.
- Persistent `applications` and `analysis_tasks` records.
- Celery worker for async scoring, keyword match and summary generation.
- Idempotency keys for repeated create requests so retries do not duplicate accepted work.
- Attempt counting on each async task to make retries and broker failures measurable.
- Retry endpoint for queued or failed tasks when Redis or the worker recovers.
- Internal metrics endpoint and UI section for pipeline status.
- `X-Request-ID` tracing across the Node gateway and FastAPI backend.
- Timeout-protected Node client calls to FastAPI.
- Consistent FastAPI error envelopes for HTTP and validation failures.
- Node preserves FastAPI error status/code/request ID instead of collapsing every backend error into `502`.
- Health check for database connectivity.
- Alembic migrations for production schema changes.
- Structured FastAPI request logs with request ID, method, path, status code and duration.
- GitHub Actions CI for FastAPI tests and Node test/typecheck/build gates.

## Architecture

The project is split by service and responsibility:

- `apps/web/app/`: Next.js route tree and API handlers.
- `apps/web/features/analyzer/`: analyzer feature components, state hook, browser API client and styles.
- `apps/web/server/python-api/`: typed Node client for the FastAPI backend.
- `services/api/app/api/`: FastAPI dependencies, router composition and HTTP routes.
- `services/api/app/services/`: workflow logic for analysis, retry and metrics.
- `services/api/app/middleware.py`: request tracing middleware.
- `services/api/app/logging.py`: structured request logging.
- `services/api/app/errors.py`: API error envelope handlers.
- `services/api/app/tasks.py`: Celery worker implementation.
- `services/api/alembic/`: production database migrations.

See `docs/architecture.md` for the dependency rules.

## API Contract

Node gateway:

- `POST /api/applications`
- `GET /api/applications/:id`
- `POST /api/applications/:id/retry`
- `GET /api/metrics`

FastAPI backend:

- `POST /analyze`
- `GET /tasks/{id}`
- `POST /tasks/{id}/retry`
- `GET /metrics`
- `GET /health`

`POST /api/applications` and `POST /analyze` accept an optional `idempotencyKey`. The Node gateway also maps an incoming `Idempotency-Key` header into the payload when the body does not already include one.

## Reliability Behavior

- Docker runs `alembic upgrade head` before serving the FastAPI API.
- FastAPI commits the application and task rows before publishing to Celery.
- If Redis is unavailable during publish, the task remains `queued` and stores `broker_error`.
- Each publish attempt increments `attempt_count`, including failed broker publishes.
- Repeating a create request with the same idempotency key returns the existing application/task with `idempotent_replay=true`.
- `POST /tasks/{id}/retry` clears stale output, requeues the task and records a new broker error if Redis is still unavailable.
- Completed tasks return `409` on retry to avoid accidental duplicate processing.
- Node returns `400` for invalid gateway payloads before calling FastAPI.
- `/metrics` reports application count, task count, status distribution, broker errors, pending work, completed work, average completed score and total attempts.
- Node propagates incoming `X-Request-ID` to FastAPI and FastAPI returns it on every response.
- `PYTHON_API_TIMEOUT_MS` prevents the Node gateway from waiting forever on backend calls.
- Gateway error responses preserve backend status and structured error metadata when FastAPI returns an error envelope.
- FastAPI emits structured logs for every request so gateway/backend failures can be traced by request ID.

## Local Docker Run

```powershell
docker compose up --build
```

Services:

- Web gateway: `http://localhost:3000`
- FastAPI: `http://localhost:8001`
- PostgreSQL: `localhost:5434`
- Redis: `localhost:6379`

## Local Validation

```powershell
pnpm --dir apps/web install
pnpm test
pnpm typecheck
pnpm build
pnpm db:migrate

python -m venv services/api/.venv
.\services\api\.venv\Scripts\python.exe -m pip install -r services/api/requirements.txt
.\services\api\.venv\Scripts\python.exe -m pytest services/api/tests
```

CI runs Alembic against a temporary SQLite database, then runs pytest, Vitest, TypeScript and Next.js build.

## Failure Mode

The FastAPI service writes the task row before publishing to Celery. If Redis or the worker is down, the task remains stored as `queued` with broker error metadata, so it can be retried instead of disappearing.

## Interview Trade-Offs

- HTTP between Node and FastAPI keeps service boundaries explicit and easy to debug.
- Redis/Celery adds operational complexity, but prevents long scoring work from blocking user-facing requests.
- PostgreSQL is the source of truth; Redis is treated as transport, so broker failure does not delete accepted work.
- Idempotency adds a small persistence constraint, but prevents duplicate jobs when clients retry after timeouts.
- Metrics make failures visible instead of forcing operators to inspect raw database rows.
- The internal secret is intentionally simple for the portfolio version; production would move to service identity, network controls or signed service tokens.

See `docs/runbook.md` for operational checks and failure handling.
