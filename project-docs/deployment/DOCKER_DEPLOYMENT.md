# Production Docker deployment

## Services and network boundaries

`infrastructure/docker-compose.production.yml` defines:

- **web:** unprivileged Nginx serving the React build and proxying `/api/`, `/health`, and `/ready` to FastAPI.
- **api:** FastAPI, runs Alembic migrations before starting Uvicorn, and exposes readiness checks internally.
- **worker:** independent MySQL transactional-outbox to MongoDB projection process.
- **mysql:** MySQL 8.4 with a persistent named volume and health check.
- **redis:** Redis 7.4 with AOF persistence and password authentication.
- **mongodb:** MongoDB 8 with root administration credentials, a bootstrap init script, and a separate least-privilege `readWrite` application user for `task_management`.

Only Nginx publishes a host port. The API and data services are on an internal Docker network. The Nginx service joins both the edge and backend networks to reach the API.

## Configure secrets

```bash
./scripts/production.sh init
```

Enter the exact public HTTPS browser origin, including scheme and hostname, for example `https://tasks.example.com`. The helper generates unique high-entropy hexadecimal credentials for the API, MySQL, Redis, and MongoDB, stores them in `.env.production` with mode `0600`, and does not print them. Keep `.env.production` out of version control and back it up securely. The helper uses an isolated Docker client configuration for public image pulls, so it does not require Docker Hub credentials or a Linux password.

## Validate and start

```bash
./scripts/production.sh config
./scripts/production.sh up
./scripts/production.sh ps
```

Open `http://localhost:${WEB_PORT:-8080}` for a local smoke test. Check `/health` and `/ready` through the Nginx listener. `api` applies database migrations on container startup; ensure a verified backup exists before deploying schema changes to important data.

## TLS and proxy requirements

The bundled Nginx container listens on HTTP port 8080. It is not a public TLS endpoint. Put a maintained TLS ingress/load balancer in front, configure HTTPS and certificate renewal there, and set `PUBLIC_ORIGIN` to the HTTPS origin. The ingress must preserve the host and set `X-Forwarded-Proto: https`. Uvicorn currently trusts forwarded headers from all peers on the private backend network; keep that network private and ensure only the Nginx service is allowed to reach the API in the deployed environment. Review trusted proxy CIDRs if the network topology changes.

## Persistence, backups, and operations

Named volumes persist MySQL, Redis AOF, and MongoDB data. This does not replace backups. Configure encrypted off-host backups, retention, monitoring, restore drills, and an incident-tested recovery procedure before production use. Pin and scan image digests as part of release hardening. Configure resource limits, log retention, and alerting for API readiness, worker failures, disk usage, and database availability.

## Important limitations

- This compose stack is a deployment baseline, not a claim of production certification.
- Redis uses password authentication but no TLS; keep it on the private network or use a managed TLS-enabled Redis service.
- No automated image publishing, production deployment, TLS certificate management, or rollback workflow is included yet.
- Run the stack against a clean staging environment and execute the backup/restore drill before production data is placed in it.
