# Copilot instructions
Follow AGENTS.md. Preserve modular-monolith boundaries. MySQL is authoritative for transactional entities; Redis is cache/ephemeral state; MongoDB stores activity and flexible metadata. Add tests and update docs for every behavior change. Do not invent credentials or bypass authorization.
