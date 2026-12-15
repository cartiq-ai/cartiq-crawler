import json

import pytest

from models.domain import RateLimitType
from services import rate_limiter as rate_limiter_module
from services.rate_limiter import RateLimiter


class FakeRedis:
    """Minimal in-memory async Redis fake: only get/setex are used."""

    def __init__(self):
        self.store = {}

    async def get(self, key):
        return self.store.get(key)

    async def setex(self, key, ttl, value):
        self.store[key] = value


def make_limiter(limit=2):
    redis = FakeRedis()
    limiter = RateLimiter(redis)

    async def settings(domain):
        return RateLimitType.MINUTE, limit

    limiter._get_domain_settings = settings
    return limiter, redis


@pytest.mark.asyncio
async def test_first_call_stores_a_json_bucket_and_consumes_a_token():
    limiter, redis = make_limiter(limit=2)

    assert await limiter.is_rate_limited("example.com") is False

    [stored] = redis.store.values()
    bucket = json.loads(stored)  # must be JSON, not a Python dict repr
    assert bucket["tokens"] == 1  # the first request consumes one token


@pytest.mark.asyncio
async def test_second_call_parses_the_stored_bucket():
    limiter, _ = make_limiter(limit=2)

    assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is False


@pytest.mark.asyncio
async def test_exhausted_bucket_is_rate_limited():
    limiter, _ = make_limiter(limit=2)

    assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is True


@pytest.mark.asyncio
async def test_bucket_refills_over_time(monkeypatch):
    limiter, _ = make_limiter(limit=60)  # 60/minute refills one token/second
    now = [1_000_000.0]
    monkeypatch.setattr(rate_limiter_module.time, "time", lambda: now[0])

    for _ in range(60):
        assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is True

    now[0] += 2  # two seconds later, two tokens have refilled
    assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is False
    assert await limiter.is_rate_limited("example.com") is True


@pytest.mark.asyncio
async def test_throttle_guidance_for_empty_bucket():
    limiter, _ = make_limiter(limit=2)

    guidance = await limiter.get_throttle_guidance("example.com")

    assert guidance == {
        "should_throttle": False,
        "delay_seconds": 0,
        "rate_limit_type": "minute",
        "rate_limit_value": 2,
    }


@pytest.mark.asyncio
async def test_throttle_guidance_for_nearly_empty_bucket(monkeypatch):
    limiter, _ = make_limiter(limit=60)
    now = [1_000_000.0]
    monkeypatch.setattr(rate_limiter_module.time, "time", lambda: now[0])

    for _ in range(60):
        assert await limiter.is_rate_limited("example.com") is False

    guidance = await limiter.get_throttle_guidance("example.com")
    assert guidance["should_throttle"] is True
    assert guidance["delay_seconds"] == pytest.approx(1.0)
    assert guidance["rate_limit_type"] == "minute"
    assert guidance["rate_limit_value"] == 60
