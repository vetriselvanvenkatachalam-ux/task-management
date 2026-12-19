# Deployment
Local: Docker Compose for MySQL, Redis and MongoDB; backend/frontend can run natively.
Production: containerized API and worker, static React behind Nginx/reverse proxy, TLS, managed or secured databases, health checks, backups, structured logs and metrics.
Never use development passwords in production. Run Alembic migrations as controlled release step. Readiness checks dependencies; liveness checks process health.
