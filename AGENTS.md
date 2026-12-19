# Repository instructions
- Read README and project-docs before architecture changes.
- Keep modular monolith unless accepted ADR authorizes service extraction.
- MySQL owns transactional entities; Redis is cache/ephemeral state; MongoDB owns activity projections and flexible metadata.
- Never commit secrets. Use .env and placeholder-only .env.example.
- Keep routers thin; business rules in services; persistence in repositories.
- Enforce project-level object authorization on every resource operation.
- Use Alembic migrations; do not rely on create_all in production.
- Add tests and update docs, changelog, TASKS.md for meaningful changes.
