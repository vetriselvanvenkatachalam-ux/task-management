"""Small Redis-backed fixed-window limiter for sensitive authentication routes."""
import logging

from fastapi import HTTPException
from redis.exceptions import RedisError

from app.database.redis_client import redis_client

logger = logging.getLogger(__name__)


def enforce_rate_limit(key: str, limit: int, window_seconds: int) -> None:
    """Reject requests over the fixed-window limit; fail open if Redis is unavailable."""
    try:
        count = redis_client.incr(key)
        if count == 1:
            redis_client.expire(key, window_seconds)
    except RedisError:
        logger.exception("Authentication rate limiter unavailable; allowing request")
        return

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many authentication attempts. Please try again later.",
            headers={"Retry-After": str(window_seconds)},
        )
