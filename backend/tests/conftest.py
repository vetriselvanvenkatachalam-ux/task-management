import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.database.mysql import get_db
from app.models import Base
from app.core import rate_limit

@pytest.fixture()
def client(monkeypatch):
    class TestRateLimitStore:
        def __init__(self):
            self.counts = {}
        def incr(self, key):
            self.counts[key] = self.counts.get(key, 0) + 1
            return self.counts[key]
        def expire(self, _key, _seconds):
            return True

    # Isolate request-rate counters between API tests; never depend on shared Redis state.
    monkeypatch.setattr(rate_limit, "redis_client", TestRateLimitStore())
    engine=create_engine("sqlite+pysqlite:///:memory:",connect_args={"check_same_thread":False},poolclass=StaticPool)
    @event.listens_for(engine,"connect")
    def enable_fk(dbapi_connection, _):
        cursor=dbapi_connection.cursor();cursor.execute("PRAGMA foreign_keys=ON");cursor.close()
    Base.metadata.create_all(engine)
    TestingSession=sessionmaker(bind=engine,autoflush=False,autocommit=False)
    def override_db():
        db=TestingSession()
        try: yield db
        finally: db.close()
    app.dependency_overrides[get_db]=override_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()
