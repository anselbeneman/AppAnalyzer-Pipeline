# Node + FastAPI Worker System Architecture

## Components

- Next.js is the user-facing gateway and forwards requests through its typed Python client.
- FastAPI owns request validation, persistence, idempotency and task state.
- PostgreSQL is the durable source of truth.
- The transactional outbox stores a publish intent in the same transaction as the application and task.
- A dedicated dispatcher publishes outbox events to Celery/Redis.
- Celery workers process analysis tasks and atomically claim queued records.

## Durable task lifecycle

1. The API inserts an application, queued task and pending outbox event in one transaction.
2. The dispatcher claims due events using row locks (SKIP LOCKED) and a recoverable processing lease.
3. It publishes the event to Celery and marks it published only after broker acceptance.
4. Workers atomically change queued to processing; duplicate deliveries cannot process an already claimed/completed task.
5. Results are committed to PostgreSQL.

The outbox provides **at-least-once delivery**. It cannot guarantee exactly-once publication across a database/broker boundary: if the dispatcher crashes after broker acceptance but before marking the event published, a duplicate message may be sent. Worker idempotency makes that safe.

## Idempotency

The API stores a SHA-256 fingerprint of normalized request fields. A repeated idempotency key with the same payload replays the original task. A key reused with different content returns HTTP 409. The unique database constraint remains the final concurrency guard.

## Retry semantics

Only failed tasks can be manually retried. A retry resets result fields, returns the task to queued and inserts another outbox event transactionally. Completed tasks cannot be retried. Worker attempt count records actual processing claims, not broker publish attempts.

## Service boundaries and observability

- Route handlers remain thin; workflow logic lives in services.
- Node propagates X-Request-ID to FastAPI.
- FastAPI emits structured request logs; request/resume content must never be logged.
- Outbox publish failures store a sanitized message, while detailed exception traces remain in dispatcher logs.
- Monitor pending outbox age, queued task age, failed tasks, dispatcher failures and worker health.

## Production constraints

Production requires PostgreSQL, a strong internal secret, TLS-protected Redis (rediss://) and Alembic-managed schema changes. The Compose stack is for local development only. See production-hardening.md.
