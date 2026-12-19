# End-to-End Connection Design
## React -> FastAPI
Axios base URL from VITE_API_BASE_URL; versioned JSON API under /api/v1. Prefer secure HTTP-only refresh cookies and short-lived access tokens.
## FastAPI -> MySQL
SQLAlchemy 2.x sessions; repositories own SQL; MySQL transactions protect related writes; Alembic manages schema.
## FastAPI -> Redis
Cache-aside reads; cache miss reads MySQL and stores with TTL. Commit MySQL before invalidating cache. Redis failure falls back to MySQL.
## FastAPI/worker -> MongoDB
Activity documents use unique event_id and indexes on task_id/project_id/created_at. MySQL outbox is durable; worker delivery is at-least-once and MongoDB writes are idempotent.
## Events
Outbox polling worker processes bounded batches, retries failures, records attempts. Redis Streams can be added as dispatch, not as the only durable event record.
## Realtime
Start with query refetch/polling; add WebSocket/SSE after authorization and reconnect behavior are tested.
