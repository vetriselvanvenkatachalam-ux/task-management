# Task Management System
React + FastAPI modular monolith + MySQL + Redis + MongoDB.

MySQL is the source of truth for transactional entities. Redis is cache/ephemeral state only. MongoDB stores activity projections and flexible metadata. A worker projects durable MySQL outbox events.

## Run
1. Copy .env.example to .env and change development credentials.
2. Start databases: `./scripts/compose.sh up -d`
3. Backend: `cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload`
4. Frontend: `cd frontend && npm install && npm run dev`
5. API docs: http://localhost:8000/docs; UI: http://localhost:5173

## Database and workers
- Database host ports: MySQL 3307, Redis 6380, MongoDB 27018.
- Apply schema changes: `cd backend && .venv/bin/alembic upgrade head`
- Run the MongoDB activity projector: `cd backend && .venv/bin/python scripts/run_outbox_worker.py`
- Run one worker batch: `cd backend && .venv/bin/python scripts/run_outbox_worker.py --once`

## Authentication
Register at `POST /api/v1/auth/register`, log in at `POST /api/v1/auth/login`, then pass the returned access token as `Authorization: Bearer <token>` for protected project, task, comment, and label endpoints. `GET /api/v1/auth/me` returns the current profile.

## Frontend authentication and workspace
- `/register` creates an account and signs in automatically.
- `/login` authenticates an existing account.
- The workspace route `/` is protected and restores the session using `/api/v1/auth/me`.
- The dashboard loads the signed-in user's projects and tasks, supports owner-only project edit/archive/restore/permanent-delete actions, manages project members, and provides task comments and labels with role-aware controls. Archived projects remain visible but task mutations are blocked; permanent deletion cascades through project-owned tasks, comments, labels and memberships.
- Browser authentication uses HttpOnly access and refresh cookies, CSRF protection, refresh-token rotation, and no JWT storage in localStorage.

## Security controls currently implemented
- Production configuration rejects the development/default or short JWT signing secret.
- Production CORS configuration rejects localhost origins and requires explicit application origins.
- Registration is limited to 5 requests/hour per client IP; login is limited to 10 requests/minute per client IP using Redis fixed-window counters.
- Authentication rate limiting currently fails open if Redis is unavailable; production should use highly available Redis and alert on limiter errors.
- API responses include anti-sniffing, anti-framing, referrer and permissions policy headers; API responses are marked `Cache-Control: no-store`. HSTS is added when requests reach the app over HTTPS.

## Comments and labels API
- `POST /api/v1/tasks/{task_id}/comments` and `GET /api/v1/tasks/{task_id}/comments`
- `PATCH /api/v1/comments/{comment_id}` and `DELETE /api/v1/comments/{comment_id}` (author only)
- `POST /api/v1/projects/{project_id}/labels` and `GET /api/v1/projects/{project_id}/labels`
- `PATCH /api/v1/labels/{label_id}` and `DELETE /api/v1/labels/{label_id}` (project manager/owner only)
- `POST` / `DELETE /api/v1/tasks/{task_id}/labels/{label_id}` to attach or detach a project label.

## Browser session security
- Browser login issues an HttpOnly access cookie (15-minute lifetime) and an HttpOnly opaque refresh cookie (14-day lifetime); only a SHA-256 hash of the refresh token is stored in MySQL.
- Refresh rotates the opaque token under a row lock and extends its expiry. Logout revokes the active refresh session.
- State-changing cookie-authenticated requests require the `taskflow_csrf` double-submit cookie value in `X-CSRF-Token`.
- Cookies use `SameSite=Lax`; `AUTH_COOKIE_SECURE=true` should be set behind HTTPS in production. `AUTH_COOKIE_SECURE` defaults to enabled in production environments and disabled in development.
- Frontend Axios sends credentials, adds the CSRF header, and attempts one refresh/retry after an expired access cookie. Browser tokens are no longer stored in localStorage.
- Production deployment must serve the frontend/API on a same-site origin (or explicitly configure a reviewed cross-site cookie/CSRF policy), enforce HTTPS, and configure CORS origins narrowly.

## Project lifecycle management
- `PATCH /api/v1/projects/{project_id}` updates name/description and archives or restores a project (owner only).
- `DELETE /api/v1/projects/{project_id}` permanently deletes the project and its dependent tasks, comments, labels and memberships (owner only). A transactional `project.deleted` event is written before the project is removed.
- Archived projects are retained in the project list for restoration; task create/update/delete is rejected with HTTP 409 while archived.

## Project member management
- `GET /api/v1/projects/{project_id}/members` lists members visible to project members.
- `POST /api/v1/projects/{project_id}/members` adds an existing active user by email.
- `PATCH /api/v1/projects/{project_id}/members/{member_id}` updates a member role.
- `DELETE /api/v1/projects/{project_id}/members/{member_id}` removes a member.
- Owners and project managers can add/remove regular members; only the owner can appoint project managers or change/remove another project manager. The owner cannot be removed or demoted.
- The dashboard provides a Members dialog with role controls and member removal.

## Project activity feed
- `GET /api/v1/projects/{project_id}/activity?limit=50` reads the MongoDB activity projection (limit 1–100).
- Project membership is checked before the activity collection is queried.
- Start the outbox projector with `cd backend && .venv/bin/python scripts/run_outbox_worker.py` to continuously populate MongoDB from MySQL outbox events.

## Container deployment
- Development databases: `./scripts/compose.sh up -d` (MySQL, Redis, MongoDB).
- Production stack: run `./scripts/production.sh init` and enter the public HTTPS origin. The script generates strong credentials without displaying them; then run `./scripts/production.sh config` and `./scripts/production.sh up`.
- The production stack contains MySQL, password-protected Redis, authenticated MongoDB, FastAPI, the outbox worker, and an unprivileged Nginx frontend/reverse proxy. Only the web port is published; data services and the API remain on a private Docker network.
- The production Nginx listener is HTTP on `WEB_PORT`; terminate TLS at a trusted ingress/load balancer and forward HTTPS traffic before exposing it publicly. The production helper uses an isolated Docker client config for public pulls, so it does not require a Docker Hub password or Linux password.
- See [Production Docker deployment](project-docs/deployment/DOCKER_DEPLOYMENT.md) and [CI/CD](project-docs/deployment/CI_CD.md).

## Automated tests and quality checks
GitHub Actions runs backend tests, Python compilation, frontend unit tests, a production frontend build, npm and Python dependency audits, and backend/frontend container builds on pushes and pull requests to `main`, `master`, and `develop`. The workflow can also be started manually from the Actions tab.

Backend tests and schema drift check:
```bash
cd backend
.venv/bin/pytest -q
.venv/bin/alembic check
```
Frontend unit tests, browser E2E tests, production build and dependency audit:
```bash
cd frontend
npm test
npm run test:e2e
npm run build
npm audit
```
Playwright uses the system Chrome executable at `/usr/bin/google-chrome` by default. Set `CHROME_EXECUTABLE_PATH` to override it. The E2E suite uses the configured local MySQL database and creates uniquely named test users/projects/tasks. Its command clears only development/test authentication rate-limit counters before the run and refuses to do so in production.

## Health checks
- `GET /health` reports process health.
- `GET /ready` checks MySQL, Redis, and MongoDB and returns HTTP 503 if a dependency is unavailable.

See project-docs for HLD, LLD, connections, database, API, testing and deployment. The FastAPI workbook is the canonical 108-topic checklist; update status only after exercise and test evidence. Generate a strong production JWT secret with `openssl rand -hex 32`.
