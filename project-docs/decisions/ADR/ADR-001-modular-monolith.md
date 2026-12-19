# ADR-001: Modular Monolith
Status: Accepted.
Context: microservices add distributed consistency and operations overhead before scale need is proven.
Decision: one FastAPI deployable with capability modules and layered boundaries; worker is separate process from same codebase.
Consequences: simple transactions/development now; extract a service only when scaling, team ownership or reliability justifies it.
