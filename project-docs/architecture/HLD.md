# High-Level Design
Browser -> React SPA -> FastAPI API -> MySQL / Redis / MongoDB.
React owns presentation, navigation and client state. FastAPI owns authentication, authorization, validation, business rules and orchestration. MySQL owns users, projects, memberships, tasks, comments, labels and outbox. Redis owns cache, rate limits and short-lived coordination only. MongoDB owns activity documents and flexible task metadata. A background worker projects durable outbox events and triggers notifications.
Initial deployment: static React, one FastAPI modular monolith, one worker process, independent database services.
Quality attributes: security, consistency, maintainability, observability, testability and recoverability.
