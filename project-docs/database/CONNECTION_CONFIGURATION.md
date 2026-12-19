# Connection Configuration
All connection strings are loaded from the root .env through Pydantic Settings.
- MySQL SQLAlchemy URL is constructed with URL.create so credentials are safely escaped.
- Redis client uses redis-py and decoded responses.
- MongoDB uses PyMongo with a bounded server selection timeout.
- Do not ping/connect to every database on every request. Use startup/readiness checks and dependency injection.
- Docker Compose maps host ports 3307 (MySQL), 6380 (Redis), and 27018 (MongoDB) to container defaults to avoid clashing with existing local MySQL/MongoDB services.
