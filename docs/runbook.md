# Node + FastAPI Worker System Runbook

## Release Checklist

1. Set `DATABASE_URL`, `REDIS_URL`, `CELERY_BROKER_URL`, `CELERY_RESULT_BACKEND` and `INTERNAL_API_SECRET`.
2. Run `pnpm db:migrate` or `python -m alembic upgrade head` from `services/api`.
3. Start FastAPI with `uvicorn app.main:app --host 0.0.0.0 --port 8001`.
4. Start the Celery worker with `celery -A app.celery_app.celery_app worker --loglevel=info`.
5. Start the Next.js gateway with `pnpm --dir apps/web start`.
6. Verify `GET /health` on FastAPI and `GET /api/metrics` through the gateway.

## Incident Checks

- Database unavailable: `/health` fails; check `DATABASE_URL`, migrations and Postgres status.
- Redis unavailable: accepted tasks stay `queued` with `broker_error`; retry after Redis recovers.
- Worker down: queued tasks remain in PostgreSQL; restart worker and retry unfinished tasks if needed.
- Duplicate client submit: use `idempotencyKey`; repeated requests should return `idempotent_replay=true`.
- Gateway timeout: inspect `PYTHON_API_TIMEOUT_MS`, FastAPI logs and matching `X-Request-ID`.

## Observability

FastAPI logs every request with `request_id`, `method`, `path`, `status_code` and `duration_ms`. The Node gateway propagates incoming `X-Request-ID` to FastAPI.
