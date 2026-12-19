# Implementation Log

## 2026-12-19 — Database, authentication, and API foundation
- Added SQLAlchemy entities: users, projects, project_members, tasks, comments, labels, task_labels, outbox_events.
- Added JWT HS256 bearer authentication and Argon2 password hashing.
- Added registration, login, and current-user endpoints.
- Added project and task CRUD services/routes with project membership checks.
- Added Alembic migration history and applied the current head to MySQL.
- Verified all eight domain tables plus alembic_version exist in MySQL.
- Verified MySQL SELECT 1, Redis PING, and MongoDB ping.
- Backend test suite: 7 passed.

## 2026-12-19 — Redis cache and readiness checks
- Added Redis JSON cache helpers with a 30-second TTL and fail-open behavior when Redis is unavailable.
- Cached per-user project lists and per-project task lists.
- Added cache invalidation after project creation and task create/update/delete.
- Project membership is checked before returning a cached task list; cache does not bypass authorization.
- Updated GET /ready to probe MySQL, Redis, and MongoDB and return HTTP 503 when any dependency is unavailable.
- Verified compileall, 7 backend tests, Alembic schema check, and live /health and /ready endpoints.

## 2026-12-19 — Transactional outbox and MongoDB projection worker
- Project creation and task create/update/delete now write outbox events in the same MySQL transaction as the domain change.
- Added a polling worker at backend/scripts/run_outbox_worker.py.
- Worker reads pending outbox rows with row locking, projects them to MongoDB activity_events, and marks successful events processed.
- MongoDB projection uses a unique event_id and $setOnInsert upsert for idempotent retries.
- Failed projections increment the outbox attempts counter for later retry.
- Added a regression test for project/task outbox event creation. Backend suite: 8 passed.
- Live integration verified: 3 MySQL outbox events processed and 3 MongoDB activity documents found; temporary test records were cleaned up.

## 2026-12-19 — Comments and labels APIs
- Added comment create/list/update/delete endpoints scoped to accessible tasks; only the comment author can edit or delete their comment.
- Added project label create/list/update/delete endpoints with project membership checks; label update/delete require project-manager privileges.
- Added task-label attach/detach endpoints and enforced that task and label belong to the same project.
- Added request/response schemas, input validation, duplicate-label conflict handling, and tests for CRUD, authorization, validation, and missing resources.
- Backend suite: 11 passed.

## Current limitations
- Frontend authentication, project CRUD, and task board integration are pending.
- Add production-grade refresh-token rotation, rate limiting, audit controls, and secret management before deployment.


## 2026-12-19 — React authentication and live dashboard
- Added login and registration pages wired to the FastAPI authentication endpoints.
- Added AuthContext session restoration through GET /api/v1/auth/me, logout, and protected routes.
- Added Axios bearer-token request interceptor and handling for expired/invalid sessions.
- Connected dashboard to project and task list APIs and rendered live task status columns and project cards.
- Verified production frontend build with Vite (143 modules transformed).
- Backend regression suite remains 11 passing tests; Alembic schema check remains clean.


## 2026-12-19 — Project and task management UI
- Added project creation form and live project cards.
- Added task creation/editing/deletion with status, priority, due date and optional assignee ID.
- Added HTML drag-and-drop Kanban transitions backed by PATCH /api/v1/tasks/{task_id}.
- Added task detail view with comment listing/creation, project label creation, task label listing and attachment.
- Added GET /api/v1/tasks/{task_id}/labels and included due_at in TaskRead.
- Corrected task updates to permit clearing nullable assignee_id and due_at fields.
- Frontend production build and backend regression tests run after implementation.


## 2026-12-19 — MongoDB activity timeline
- Added GET /api/v1/projects/{project_id}/activity with project membership authorization and a validated 1–100 event limit.
- Reads only the MongoDB activity_events projection, sorted newest-first, and excludes MongoDB internal _id.
- Added React recent-activity timeline aggregating accessible project feeds.
- Added API tests for projection response, access denial and invalid limits.


## 2026-12-19 — Browser automation, dependency updates and security baseline
- Added Playwright configuration using the installed system Chrome and a full browser workflow covering registration, project creation, task creation, comments, labels, drag-and-drop status changes, logout and re-login.
- Added a second browser test for protected-route redirects and invalid login feedback. Playwright suite: 2 passed.
- Added Vitest tests for API error normalization: 3 passed.
- Fixed auth forms and dashboard notices to safely render FastAPI validation detail arrays.
- Upgraded React Router, Vite, Vitest and the React Vite plugin to patched compatible releases; `npm audit` now reports zero vulnerabilities.
- Added production-only validation for JWT signing secret length/default values and explicit non-local CORS origins.
- Added Redis fixed-window limits: registration 5/hour and login 10/minute per client IP. Limiter intentionally fails open on Redis outage; this is documented as an operational caveat.
- Added anti-sniffing, anti-framing, referrer, permissions-policy, API no-store and HTTPS HSTS response headers.
- Backend suite: 19 passed; Alembic check: no new upgrade operations; frontend unit tests: 3 passed; Playwright: 2 passed; production build passed; npm audit: 0 vulnerabilities.


## 2026-12-19 — Project member management
- Added project member list/add/update-role/remove endpoints backed by existing project_members records.
- Added member lookup by active account email; duplicate and unknown members return explicit conflict/not-found responses.
- Enforced owner/manager policy: owner appoints managers; managers can add/remove regular members; project owner cannot be demoted or removed; managers cannot remove another manager.
- Member changes write project-scoped transactional outbox events for the MongoDB activity timeline.
- Added React project member dialog with membership list, owner-controlled role selection, member invitations and removal actions.
- Added authorization/API regression coverage and extended Playwright workflow to create, promote and remove a member.
- Backend suite: 20 passed; frontend unit suite: 3 passed; Playwright suite: 2 passed.


## 2026-12-19 — Collaboration UI completion
- Added author-only comment editing and deletion controls to the task detail dialog.
- Added project label management controls: attach/detach labels on a task, edit label name/color and delete labels.
- Label edit/delete controls are displayed only to project owners and project managers; API authorization remains authoritative.
- Expanded Playwright workflow to edit/delete comments and attach/detach/edit/delete labels.
- Browser E2E suite: 2 passed.


## 2026-12-19 — Project lifecycle workflows
- Added `projects.is_archived` and Alembic revision `7c1a9e4d2f10`.
- Added owner-only project update, archive/restore, and permanent delete endpoints.
- Project lifecycle changes are written to the transactional outbox (`project.updated`, `project.archived`, `project.restored`, `project.deleted`).
- Archived projects remain visible and restorable; task create/update/delete operations return HTTP 409 while archived.
- Added dashboard controls and Playwright coverage for edit/archive/restore/delete.
- Verification: backend pytest 22 passed; frontend Vitest 3 passed; Playwright 2 passed; Vite production build passed; Alembic schema drift check passed.


## 2026-12-19 — Cookie sessions and refresh rotation
- Replaced browser localStorage bearer-token storage with HttpOnly access and refresh cookies.
- Added MySQL `user_sessions` table storing only SHA-256 refresh-token hashes; migration `8d2b6c4f1a90`.
- Added refresh rotation with row locking, session expiry and revocation on logout.
- Added double-submit CSRF cookie/header validation for unsafe cookie-authenticated requests.
- Added frontend credentialed requests, CSRF header, one-shot refresh/retry, and unauthorized-session handling.
- Kept bearer authentication compatibility for non-browser clients.
- Verification: backend pytest 23 passed; Alembic reports no schema drift; frontend unit tests 3 passed; Vite production build passed; Playwright E2E 2 passed.


## Production container baseline (2026-12-19)

- Added a non-root FastAPI/worker image and a multi-stage React + unprivileged Nginx image.
- Added a production Compose topology for MySQL, password-protected Redis, authenticated MongoDB, API, outbox worker, and web proxy. Only the web port is published; internal services are on a private Docker network.
- Added MongoDB bootstrap to create a least-privilege application user rather than connecting the API as root. Verified app-user authentication in an isolated MongoDB container.
- Added `scripts/production.sh` to generate random credentials without printing them and to manage config/build/up/status/logs/down. It uses an isolated Docker CLI config so public image pulls do not invoke the desktop credential helper.
- Added deployment guide and Docker ignore files.
- Validation: production Compose configuration parsed; API and worker container imports passed; Nginx syntax and HTTP health endpoint smoke test passed; backend/frontend images built successfully. Full multi-service production deployment and TLS ingress are not yet run.
