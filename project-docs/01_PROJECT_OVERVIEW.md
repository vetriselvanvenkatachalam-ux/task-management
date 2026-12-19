# Project Overview
Goal: collaborative task management app and practical system-design learning project.
Scope: authentication, users, roles, projects, membership, tasks, assignment, status/priority, labels, comments, activity timeline, notifications, dashboard, filters and auditability.
Architecture: modular monolith. One FastAPI deployment with separated business modules and internal layers; worker runs as separate process from same codebase.
Definition of done: React UI calls versioned APIs; MySQL CRUD/migrations work; Redis cache/rate limits are tested; MongoDB activity/metadata CRUD works; authorization, tests, Docker and docs are complete.
