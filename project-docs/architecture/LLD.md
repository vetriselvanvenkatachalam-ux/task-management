# Low-Level Design
Request flow: router -> auth dependency -> permission policy -> Pydantic schema -> service -> repository -> DB adapter.
Task creation: authenticate; verify project permission; validate assignee membership; begin MySQL transaction; insert task and outbox event; commit; invalidate Redis keys; worker projects event into MongoDB using stable event_id; notification adapter handles eligible event.
Error contract: 400 business input; 401 unauthenticated; 403 forbidden; 404 missing/inaccessible; 409 conflict; 422 schema validation; 429 rate limited; 500 unexpected.
Use transactions for related writes and optimistic versioning for conflicting updates. Retryable operations must be idempotent.
