import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import Settings
import app.core.rate_limit as rate_limit


def test_production_settings_reject_default_or_short_secret():
    with pytest.raises(ValueError, match="SECRET_KEY"):
        Settings(environment="production", secret_key="short", cors_origins=["https://app.example.com"])


def test_production_settings_reject_local_cors_origin():
    with pytest.raises(ValueError, match="CORS_ORIGINS"):
        Settings(environment="production", secret_key="s" * 48, cors_origins=["http://localhost:5173"])


def test_production_settings_accept_explicit_secure_values():
    settings = Settings(environment="production", secret_key="s" * 48, cors_origins=["https://app.example.com"])
    assert settings.environment == "production"


class FakeRedis:
    def __init__(self):
        self.counts = {}
        self.expirations = {}

    def incr(self, key):
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    def expire(self, key, seconds):
        self.expirations[key] = seconds
        return True


def test_rate_limit_allows_limit_and_rejects_next_request(monkeypatch):
    fake = FakeRedis()
    monkeypatch.setattr(rate_limit, "redis_client", fake)
    rate_limit.enforce_rate_limit("auth:test", limit=2, window_seconds=60)
    rate_limit.enforce_rate_limit("auth:test", limit=2, window_seconds=60)
    assert fake.expirations["auth:test"] == 60
    with pytest.raises(HTTPException) as error:
        rate_limit.enforce_rate_limit("auth:test", limit=2, window_seconds=60)
    assert error.value.status_code == 429
    assert error.value.headers["Retry-After"] == "60"


def test_rate_limit_fails_open_when_redis_is_unavailable(monkeypatch):
    class BrokenRedis:
        def incr(self, _key):
            raise RedisConnectionError("offline")

    monkeypatch.setattr(rate_limit, "redis_client", BrokenRedis())
    rate_limit.enforce_rate_limit("auth:offline", limit=1, window_seconds=60)


def test_security_headers_are_present(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert response.headers["permissions-policy"] == "camera=(), microphone=(), geolocation=()"
