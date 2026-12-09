"""Redis-backed atomic daily quotas shared across API workers and instances.

The in-memory quota dictionaries remain the development/test fallback. Production
startup requires REDIS_URL, and the API fails closed if Redis becomes unavailable.
"""
from __future__ import annotations

import os
from typing import Sequence

_REDIS_CLIENT = None
_REDIS_URL: str | None = None

# Validate every quota before incrementing any key; otherwise callers can exhaust
# one dimension while another dimension rejects the request.
_ATOMIC_LIMIT_SCRIPT = r"""
for i = 1, #KEYS do
  local current = tonumber(redis.call('GET', KEYS[i]) or '0')
  local limit = tonumber(ARGV[i])
  if current >= limit then
    return {i, current}
  end
end
for i = 1, #KEYS do
  local current = redis.call('INCR', KEYS[i])
  if current == 1 then
    redis.call('EXPIRE', KEYS[i], tonumber(ARGV[#KEYS + 1]))
  end
end
return {0, 0}
"""


def redis_is_configured() -> bool:
    return bool(os.getenv("REDIS_URL", "").strip())


def get_redis_client():
    global _REDIS_CLIENT, _REDIS_URL
    url = os.getenv("REDIS_URL", "").strip()
    if not url:
        return None
    if _REDIS_CLIENT is not None and _REDIS_URL == url:
        return _REDIS_CLIENT
    try:
        from redis import Redis
    except ImportError as exc:  # pragma: no cover - package install contract
        raise RuntimeError("REDIS_URL is set but the redis Python package is missing.") from exc
    _REDIS_CLIENT = Redis.from_url(
        url,
        decode_responses=True,
        socket_connect_timeout=2,
        socket_timeout=2,
        health_check_interval=30,
    )
    _REDIS_URL = url
    return _REDIS_CLIENT


def check_redis() -> None:
    client = get_redis_client()
    if client is None:
        raise RuntimeError("REDIS_URL is required for the shared production rate limiter.")
    client.ping()


def enforce_shared_daily_limits(
    keys: Sequence[str], limits: Sequence[int], *, ttl_seconds: int,
) -> tuple[int, int]:
    """Atomically increment all quota keys; return (rejected_index, current_count).

    A rejected index of zero means accepted. Keys should already be namespaced and
    hashed by the caller so private learner and IP values never appear in Redis keys.
    """
    if not keys or len(keys) != len(limits):
        raise ValueError("Each rate-limit key must have exactly one positive limit.")
    if any(int(limit) < 1 for limit in limits):
        raise ValueError("Rate-limit values must be positive integers.")
    client = get_redis_client()
    if client is None:
        raise RuntimeError("REDIS_URL is not configured.")
    result = client.eval(_ATOMIC_LIMIT_SCRIPT, len(keys), *keys, *[int(x) for x in limits], int(ttl_seconds))
    return int(result[0]), int(result[1])
