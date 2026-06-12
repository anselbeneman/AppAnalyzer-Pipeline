# Node + FastAPI Worker System Architecture

## Folder Layout

```text
node-fastapi-worker-system/
  apps/
    web/
      app/                    # Next.js route tree and HTTP handlers
      features/analyzer/      # UI feature components, state hook, browser API client and styles
      server/python-api/      # typed client for the FastAPI service
        errors.ts             # backend error envelope parsing
        transport.ts          # backend timeout handling
  services/
    api/
      app/
        main.py               # FastAPI app factory and router composition
        middleware.py         # request ID tracing
        logging.py            # structured request logging
        errors.py             # consistent API error envelopes
        api/
          deps.py             # API dependencies such as internal auth
          router.py           # router composition
          routes/             # HTTP route modules
        services/
          analysis.py         # idempotency, application/task workflow and metrics logic
        models.py             # SQLAlchemy persistence models
        schemas.py            # Pydantic request/response contracts
        tasks.py              # Celery worker task implementation
        celery_app.py         # Celery configuration
        database.py           # engine/session setup
      alembic/
        versions/             # production schema migrations
```

## Dependency Rules

- Next.js `app/` files expose HTTP and page routes only.
- Frontend feature code lives under `features/`, with page composition, state, browser fetch calls and panels split into separate modules.
- The Node gateway talks to Python only through `server/python-api/`.
- `server/python-api/` owns timeout, internal headers, request ID propagation and response mapping.
- Route handlers use `server/route-errors.ts` to preserve backend error status and metadata.
- FastAPI route modules stay thin and delegate workflow logic to `services/`.
- Alembic owns production schema migrations; `create_all` is kept only as a local/test convenience behind `AUTO_CREATE_TABLES`.
- SQLAlchemy models do not import routers or services.
- Celery task code can use persistence models, but HTTP route code should not embed worker behavior directly.

## Service Boundary

The Node service is the user-facing gateway. The Python service is the backend owner of persistence, async task state, idempotency and analysis workflow. Redis/Celery is treated as transport for background work, while PostgreSQL remains the source of truth.

## Observability

Node propagates `X-Request-ID` into FastAPI. FastAPI attaches that ID to every response and includes it in error envelopes, which makes failures traceable across the gateway/backend boundary. The gateway also enforces a backend timeout through `PYTHON_API_TIMEOUT_MS`.

FastAPI emits one structured request log per request with `request_id`, `method`, `path`, `status_code` and `duration_ms`.

## Idempotency And Retries

Create requests can carry an `idempotencyKey`. FastAPI stores that key on the application row and replays the existing task response when the same key arrives again. Task publish attempts increment `attempt_count`, so retries are observable through task responses and `/metrics`.

## Why This Structure

The layout makes the interview story clearer: separate UI, Node gateway, Python API, database models, worker tasks and service-level workflow logic. Each layer has one job, so future changes like adding authentication, replacing Celery or changing the UI do not require rewriting the entire project.
