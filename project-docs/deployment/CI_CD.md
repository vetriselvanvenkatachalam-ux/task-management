# CI/CD

## Continuous integration

`.github/workflows/ci.yml` runs on pushes and pull requests targeting `main`, `master`, or `develop`, and supports manual dispatch.

Jobs:

1. **Backend tests:** Python 3.12, install `backend/requirements.txt`, compile backend modules, run pytest. Backend tests use the SQLite test fixture and do not require production services.
2. **Frontend tests/build:** Node.js 22, `npm ci`, Vitest, Vite production build, and `npm audit --audit-level=moderate`.
3. **Python dependency audit:** `pip-audit` against backend requirements.
4. **Production container builds:** Build the backend/worker image and frontend/Nginx image without publishing them.

The workflow uses read-only repository permissions and cancels superseded runs for the same ref. GitHub-hosted runners provide ephemeral environments; no application secrets are required by these jobs.

## Not yet automated

- Playwright browser E2E currently expects a running backend and configured database services; add it as a separate job with isolated service containers and migrations.
- Container image publishing still requires a registry, credentials, image scanning, and release policy; CI only builds images and does not publish them.
- Production deployment requires a selected host, environment secrets, protected deployment environment, health checks, and rollback plan. Do not add automatic production deployment before these are agreed.

## Local equivalent checks

```bash
cd backend
python -m compileall -q app scripts
.venv/bin/pytest -q

cd ../frontend
npm ci
npm test
npm run build
npm audit --audit-level=moderate
```
