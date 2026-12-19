# Database Design and CRUD Ownership
## MySQL - authoritative relational data
Tables: users, projects, project_members, tasks, comments, labels, task_labels, refresh_tokens, outbox_events. Use foreign keys, unique constraints, UTC timestamps, indexes and explicit soft-delete/retention policy.
## Redis - ephemeral/cache
Keys: task:{id}, project:{id}:task-list:{filter_hash}, dashboard:{user_id}, rate:{subject}:{window}, token-revocation keys. Apply TTLs. Redis is not source of truth.
## MongoDB - documents
Collections: task_activities (append-oriented timeline), task_metadata (custom fields/checklists), notification_history (optional delivery/read history). Unique event_id and query indexes.
## CRUD policy
Task CRUD occurs in MySQL transaction; invalidate Redis; emit outbox event; project to MongoDB. Task reads use Redis cache-aside then MySQL. Activity is inserted idempotently from outbox. Metadata writes require MySQL task existence and authorization. Audit history follows retention policy.
