# Task Status

## Completed — verified 2026-12-19
- [x] Read the FastAPI workbook and map its 108 topic rows to project documentation.
- [x] Create project folder structure and architecture documentation (HLD, LLD, connections, database ownership).
- [x] Create FastAPI backend scaffold and React/Vite frontend scaffold.
- [x] Start MySQL 8.4, Redis 7.4, and MongoDB 8 with Docker Compose.
- [x] Verify MySQL, Redis, and MongoDB connectivity.
- [x] Create SQLAlchemy domain models and apply Alembic migration to MySQL.
- [x] Implement JWT bearer authentication and Argon2 password hashing.
- [x] Implement project create/list and task create/list/update/delete endpoints.
- [x] Enforce project membership and manager-only task deletion.
- [x] Implement Redis cache-aside for project/task reads and mutation invalidation.
- [x] Implement dependency-aware /ready endpoint.
- [x] Write project/task changes to the MySQL transactional outbox.
- [x] Implement MongoDB activity projection worker with idempotent upsert and retry counter.
- [x] Verify backend compileall and pytest (19 passed in latest suite).

## Completed implementation
- [x] Run the live MySQL-outbox-to-MongoDB worker integration check (3 events processed and 3 MongoDB documents verified).
- [x] Implement comments CRUD with project access checks and author-only edits/deletes.
- [x] Implement project labels CRUD, manager-only updates/deletes, and task-label attach/detach.
- [x] Implement React register/login, JWT token handling, current-user session restoration, protected routes, logout, and authenticated API requests.
- [x] Connect dashboard to live project and task list endpoints.
- [x] Implement project creation and task create/edit/delete UI with Kanban status transitions.
- [x] Implement due-date and assignee fields in task UI.
- [x] Implement comments and project-label creation/task-label attachment UI.
- [x] Implement MongoDB-backed activity API and React timeline.
- [x] Add frontend unit tests for API error normalization (3 passing).
- [x] Add Playwright browser tests for registration, login, project/task workflows, comments, labels, drag-and-drop, logout and protected-route behavior (2 passing).
- [x] Add production secret/CORS configuration validation, Redis-backed auth rate limits and HTTP security headers.
- [x] Upgrade vulnerable frontend dependencies; `npm audit` reports zero vulnerabilities.
- [x] Verify frontend production build, backend pytest and Alembic schema drift check.
- [x] Add project member list/add/role-update/remove APIs with owner/manager authorization.
- [x] Add project member management UI with owner-only manager appointment controls.
- [x] Extend Playwright E2E coverage to invite, promote and remove a project member.
- [x] Implement owner-only project edit, archive/restore and permanent delete APIs with transactional outbox events.
- [x] Enforce read-only task mutations for archived projects and add the archive schema migration.
- [x] Add project lifecycle controls to the React dashboard and Playwright coverage for edit/archive/restore/delete.
- [x] Verify backend project lifecycle authorization and behavior (22 tests passing).

## Next milestones
1. Configure production HTTPS, trusted reverse proxy/client-IP forwarding, backup/restore drills and operational monitoring.
2. Review refresh-token reuse detection and session/device management for production hardening.
2. Add deployment automation, TLS/reverse proxy, backup/restore drills and operational monitoring.
4. Expand browser tests across multiple users, manager/member permissions and failure/recovery scenarios.

## Notes
- Redis is a cache/ephemeral store, not the source of truth.
- MySQL remains authoritative for transactional entities.
- MongoDB activity data is a projection derived from committed MySQL outbox events.
- Do not mark workbook topics complete until the associated implementation and test evidence exist.

## Production readiness additions
- [x] Add GitHub Actions CI for backend tests, Python compilation, frontend unit tests/build, and dependency audits.
- [ ] Add browser E2E execution to CI after provisioning isolated MySQL/Redis/MongoDB services and confirming browser setup.
- [x] Add backend/worker and frontend container build checks to GitHub Actions CI.
- [ ] Add image publishing after a registry, image scanning, and release policy are configured.
- [ ] Add protected-environment deployment workflow after hosting target, secrets, approvals, and rollback strategy are defined.
- [ ] Execute and verify database backup and isolated restore drill.
- [ ] Configure HTTPS reverse proxy, trusted proxy headers, and production CORS.
- [ ] Add operational monitoring, alerting, and worker supervision.
