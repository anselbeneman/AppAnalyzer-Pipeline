# Production hardening

## Delivery guarantees

Analysis creation writes the application, task, and outbox event in one database
transaction. The dispatcher publishes pending outbox events to Celery and marks
them published only after the broker accepts the message. A dispatcher lease
recovers rows left in `processing` after a crash. Publish is **at-least-once**,
not exactly-once: a crash after broker acceptance may publish again. The worker
therefore uses an atomic status transition and treats duplicate messages as
no-ops.

## Idempotency

When a caller supplies `idempotencyKey`, the API stores a SHA-256 fingerprint
of the normalized request. Reuse of the same key and same payload replays the
original task. Reuse with a different payload returns HTTP 409.

## Operational checklist

- Supply non-default, high-entropy secrets through a secret manager.
- Use managed PostgreSQL/Redis or private networks, TLS, ACLs and least-privilege
  credentials; do not expose data stores publicly.
- Run Alembic migrations as a release step, not concurrently in every API replica.
- Monitor pending outbox age, queued task age, failed tasks, dispatcher errors,
  worker availability and database connection saturation.
- Back up PostgreSQL and periodically test restoration.
- Keep request/resume content out of logs; application data is sensitive.
- Configure resource limits, health checks, TLS termination, rate limits and
  authentication/authorization at the public gateway before production traffic.

The included Compose configuration is a local development environment, not a
production deployment template.
