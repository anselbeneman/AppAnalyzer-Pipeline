# Node + FastAPI Worker System Runbook

## Local startup

1. Copy .env.example to .env; use only its local-development values.
2. Run docker compose up --build.
3. Verify the API at http://localhost:8001/health and the web gateway at http://localhost:3000.
4. Confirm the dispatcher and worker services are running.

## Release checklist

1. Inject unique secrets from a secret manager: database password, Redis password and INTERNAL_API_SECRET (at least 32 characters).
2. Set APP_ENV=production, AUTO_CREATE_TABLES=false, PostgreSQL and rediss:// broker/backend URLs.
3. Run Alembic migrations once as a release job; do not run migrations concurrently in every API replica.
4. Deploy API, dispatcher, worker and web gateway.
5. Verify health, create a test analysis, observe its outbox event publish and task complete.
6. Verify backups and restoration procedures before accepting real application/resume data.

## Incident checks

- Database unavailable: /health fails; inspect database connectivity, pool saturation and migration state.
- Redis unavailable: outbox events remain pending and retry with exponential backoff; do not delete them.
- Dispatcher stopped: pending events accumulate; restart dispatcher and monitor oldest pending event age.
- Worker stopped: tasks remain queued; restart workers. Do not mark tasks completed manually.
- Duplicate delivery: worker should return a duplicate/no-op result for already processing/completed tasks.
- Failed task: inspect worker logs using task ID, then retry via the internal retry endpoint.
- Gateway timeout: inspect PYTHON_API_TIMEOUT_MS, API logs and matching X-Request-ID.

## Data handling

Application descriptions and resume text are sensitive. Do not include them in logs, exception messages, issue reports or metrics labels. Restrict database access, encrypt backups and define a retention/deletion policy before production use.

## Observability

Track request latency/error rate, API health, DB pool usage, pending outbox count and oldest age, publish retries, queued/processing/failed task counts, worker concurrency and task duration.
