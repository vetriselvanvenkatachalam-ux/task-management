import json
from typing import Any
from app.database.redis_client import redis_client

DEFAULT_TTL_SECONDS = 30

def get_cached_json(key: str) -> Any | None:
    try:
        value = redis_client.get(key)
        return json.loads(value) if value is not None else None
    except Exception:
        # Cache failures must never make the primary API unavailable.
        return None

def set_cached_json(key: str, value: Any, ttl: int = DEFAULT_TTL_SECONDS) -> None:
    try:
        redis_client.setex(key, ttl, json.dumps(value, default=str))
    except Exception:
        pass

def delete_cached_keys(*keys: str) -> None:
    try:
        if keys:
            redis_client.delete(*keys)
    except Exception:
        pass
