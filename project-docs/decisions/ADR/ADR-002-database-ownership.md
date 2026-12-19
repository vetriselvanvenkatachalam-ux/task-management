# ADR-002: Database Ownership
Status: Accepted.
MySQL owns transactional entities. Redis is cache/ephemeral state only. MongoDB stores activity projections and flexible metadata. MySQL transactional outbox bridges committed changes to async projections. Consumers are idempotent because delivery may repeat.
