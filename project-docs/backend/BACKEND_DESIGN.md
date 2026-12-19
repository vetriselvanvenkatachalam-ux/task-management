# Backend Design
FastAPI modular monolith with auth, users, projects, tasks, comments, activities and notifications modules.
Each module uses api/router, schemas, service, repository and ORM model boundaries.
Use Pydantic settings, SQLAlchemy 2, Alembic, Redis client, PyMongo, pytest and HTTPX.
Routers are thin. Services coordinate use cases and transactions. Repositories encapsulate persistence. Database clients use application lifespan. Never expose DB access to React or accept actor_id from request body.
