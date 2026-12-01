import time
from collections import defaultdict
from functools import lru_cache

import redis.asyncio as redis

from app.core.config import get_settings

settings = get_settings()
_MEMORY_BUCKETS: dict[str, tuple[int, float]] = defaultdict(lambda: (0, 0.0))


@lru_cache
def _redis_client() -> redis.Redis:
    return redis.from_url(settings.redis_url, socket_connect_timeout=1, socket_timeout=1)


def clear_memory_rate_limits() -> None:
    """Clears the in-process fallback rate-limit table (used by test teardown)."""
    _MEMORY_BUCKETS.clear()


def _memory_rate_limit(key: str, limit: int, window_seconds: int) -> bool:
    now = time.monotonic()
    count, expires_at = _MEMORY_BUCKETS.get(key, (0, 0.0))
    if now >= expires_at:
        _MEMORY_BUCKETS[key] = (1, now + window_seconds)
        return 1 <= limit
    new_count = count + 1
    _MEMORY_BUCKETS[key] = (new_count, expires_at)
    return new_count <= limit


async def rate_limit(key: str, limit: int, window_seconds: int) -> bool:
    """Fixed-window counter backed by Redis with an in-memory fallback when
    Redis is unavailable, so brute-force login/checkout/STK protection does
    not vanish during a Redis outage."""
    try:
        client = _redis_client()
        full_key = f"ratelimit:{key}"
        count = await client.incr(full_key)
        if count == 1:
            await client.expire(full_key, window_seconds)
        return count <= limit
    except Exception:  # noqa: BLE001 - fall back to in-process rate limiter
        return _memory_rate_limit(key, limit, window_seconds)


def get_client_ip(headers: dict[str, str], client_host: str | None) -> str:
    # Only trust forwarding headers when the direct socket peer is a configured proxy.
    normalized_headers = {k.lower(): v for k, v in headers.items()}
    if client_host and client_host in settings.trusted_proxies:
        forwarded_for = normalized_headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        real_ip = normalized_headers.get("x-real-ip")
        if real_ip:
            return real_ip.strip()
    return client_host or "unknown"
