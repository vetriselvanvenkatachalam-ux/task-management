# Deployment Guide
Build frontend static assets; build backend and worker containers; provision MySQL/Redis/MongoDB privately; apply Alembic migrations; configure secrets and CORS; deploy behind TLS reverse proxy; run smoke tests; verify backups and rollback.


## CI/CD status
GitHub Actions CI is defined in `.github/workflows/ci.yml`. It validates backend tests, frontend unit tests/build, and dependency audits. Browser E2E, container publishing, and production deployment remain separate follow-up work; see [CI/CD](CI_CD.md).
