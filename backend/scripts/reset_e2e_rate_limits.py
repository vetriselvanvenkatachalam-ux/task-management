"""Clear development-only authentication counters before a local Playwright run."""
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.database.redis_client import redis_client

if settings.environment.lower() not in {"development", "dev", "test"}:
    raise SystemExit("Refusing to clear rate-limit keys outside a development/test environment")

keys = list(redis_client.scan_iter(match="auth:*"))
if keys:
    redis_client.delete(*keys)
print(f"Cleared {len(keys)} development authentication rate-limit key(s)")
