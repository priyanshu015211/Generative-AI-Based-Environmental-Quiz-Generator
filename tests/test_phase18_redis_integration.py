"""Exercises the real Redis Lua quota script in CI when REDIS_URL is supplied."""
from __future__ import annotations

import os
import uuid

import pytest

from src.security.redis_rate_limit import enforce_shared_daily_limits, get_redis_client


@pytest.mark.skipif(not os.getenv("REDIS_URL"), reason="requires a real Redis service")
def test_redis_atomic_daily_limiter_accepts_then_rejects_without_partial_increment():
    client = get_redis_client()
    assert client is not None
    prefix = f"ecoquiz:phase18:integration:{uuid.uuid4().hex}"
    keys = [f"{prefix}:learner", f"{prefix}:ip", f"{prefix}:global"]
    try:
        assert enforce_shared_daily_limits(keys, [2, 3, 4], ttl_seconds=120) == (0, 0)
        assert enforce_shared_daily_limits(keys, [2, 3, 4], ttl_seconds=120) == (0, 0)
        # Learner limit is exhausted. Other quota dimensions must not be incremented.
        assert enforce_shared_daily_limits(keys, [2, 3, 4], ttl_seconds=120) == (1, 2)
        assert client.mget(keys) == ["2", "2", "2"]
        assert all(client.ttl(key) > 0 for key in keys)
    finally:
        client.delete(*keys)
