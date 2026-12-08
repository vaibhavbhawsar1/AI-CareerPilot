import json
import time
from typing import Any, Optional
from urllib.parse import urlparse

from app.core.config import settings

try:
    import redis
    from redis.exceptions import RedisError
except Exception:  # pragma: no cover - fallback when redis package is absent
    redis = None  # type: ignore[assignment]
    RedisError = Exception  # type: ignore[misc,assignment]


_redis_client: Optional[Any] = None
_last_failure_at: float = 0.0
_FAILURE_COOLDOWN_SECONDS = 20.0


def reset_redis_client() -> None:
    """Reset cached Redis client state (used in tests and reconnects)."""
    global _redis_client, _last_failure_at
    if _redis_client is not None:
        try:
            _redis_client.close()
        except Exception:
            pass
    _redis_client = None
    _last_failure_at = 0.0


def set_redis_client_for_tests(client: Any) -> None:
    """Inject a custom Redis-compatible client (e.g. an in-memory test fake)."""
    global _redis_client, _last_failure_at
    _redis_client = client
    _last_failure_at = 0.0


def _mask_url(raw_url: str) -> str:
    if not raw_url:
        return ""
    parsed = urlparse(raw_url)
    if parsed.password:
        host = parsed.hostname or "localhost"
        port = f":{parsed.port}" if parsed.port else ""
        user = f"{parsed.username}:***@" if parsed.username else "***@"
        return f"{parsed.scheme}://{user}{host}{port}{parsed.path}"
    return raw_url


def get_redis_client() -> Optional[Any]:
    """Return an active Redis client or None cleanly when disabled or offline."""
    global _redis_client, _last_failure_at
    if not settings.REDIS_ENABLED or not settings.REDIS_URL or redis is None:
        return None
    if _redis_client is not None:
        return _redis_client
    now = time.monotonic()
    if _last_failure_at and (now - _last_failure_at) < _FAILURE_COOLDOWN_SECONDS:
        return None
    try:
        client = redis.Redis.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            socket_connect_timeout=1.0,
            socket_timeout=1.0,
        )
        client.ping()
        _redis_client = client
        _last_failure_at = 0.0
        return _redis_client
    except (RedisError, OSError):
        _last_failure_at = now
        _redis_client = None
        return None


def redis_status() -> dict[str, Any]:
    """Inspect current Redis connectivity for health checks without blocking."""
    if not settings.REDIS_ENABLED or not settings.REDIS_URL:
        return {"enabled": False, "status": "disabled", "url": ""}
    if redis is None:
        return {"enabled": False, "status": "driver_missing", "url": _mask_url(settings.REDIS_URL)}
    client = _redis_client
    try:
        if client is None:
            client = redis.Redis.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_connect_timeout=1.0,
                socket_timeout=1.0,
            )
            client.ping()
            # Keep connected client for subsequent cache operations
            globals()["_redis_client"] = client
            globals()["_last_failure_at"] = 0.0
        else:
            client.ping()
        return {"enabled": True, "status": "connected", "url": _mask_url(settings.REDIS_URL)}
    except (RedisError, OSError):
        globals()["_last_failure_at"] = time.monotonic()
        globals()["_redis_client"] = None
        return {"enabled": True, "status": "unavailable", "url": _mask_url(settings.REDIS_URL)}


def _mark_failure() -> None:
    global _redis_client, _last_failure_at
    _last_failure_at = time.monotonic()
    _redis_client = None


def cache_get_json(key: str) -> Any:
    client = get_redis_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        if not raw:
            return None
        return json.loads(raw)
    except (RedisError, OSError, ValueError):
        _mark_failure()
        return None


def cache_set_json(key: str, value: Any, ttl_seconds: Optional[int] = None) -> bool:
    client = get_redis_client()
    if client is None:
        return False
    ttl = ttl_seconds if ttl_seconds is not None else settings.CACHE_TTL_SECONDS
    try:
        payload = json.dumps(value, default=str)
        client.setex(key, max(1, int(ttl)), payload)
        return True
    except (RedisError, OSError, TypeError, ValueError):
        _mark_failure()
        return False


def cache_delete(*keys: str) -> int:
    client = get_redis_client()
    if client is None or not keys:
        return 0
    try:
        return int(client.delete(*keys))
    except (RedisError, OSError):
        _mark_failure()
        return 0


def cache_delete_pattern(pattern: str) -> int:
    client = get_redis_client()
    if client is None:
        return 0
    try:
        deleted = 0
        batch: list[str] = []
        for k in client.scan_iter(match=pattern, count=100):
            batch.append(k)
            if len(batch) >= 100:
                deleted += int(client.delete(*batch))
                batch.clear()
        if batch:
            deleted += int(client.delete(*batch))
        return deleted
    except (RedisError, OSError):
        _mark_failure()
        return 0


def invalidate_user_cache(user_id: Optional[int] = None, profile_id: Optional[int] = None) -> None:
    """Clear user-specific cached views across dashboard, jobs, recommendations, skill gaps, and resumes."""
    if user_id is not None:
        cache_delete(f"careerpilot:dashboard:{user_id}")
        cache_delete_pattern(f"careerpilot:jobs:{user_id}:*")
        cache_delete_pattern(f"careerpilot:recommendations:{user_id}:*")
        cache_delete_pattern(f"careerpilot:skill_gaps:{user_id}:*")
    if profile_id is not None:
        cache_delete_pattern(f"careerpilot:profile:{profile_id}:*")
    cache_delete_pattern("careerpilot:resume:*")


def invalidate_all_jobs_cache() -> None:
    """Clear job feed, recommendations, dashboards, and skill-gap caches after job ingestion/sync."""
    for prefix in (
        "careerpilot:jobs:*",
        "careerpilot:recommendations:*",
        "careerpilot:dashboard:*",
        "careerpilot:skill_gaps:*",
    ):
        cache_delete_pattern(prefix)
