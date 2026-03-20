import pytest
import time
from app.core.rate_limiter import TokenBucket, RateLimiter


class TestTokenBucket:
    def test_bucket_initialization(self):
        bucket = TokenBucket(capacity=10, refill_rate=1)
        assert bucket.capacity == 10
        assert bucket.tokens == 10

    def test_consume_success(self):
        bucket = TokenBucket(capacity=10, refill_rate=1)
        assert bucket.consume(5) is True
        assert bucket.tokens == 5

    def test_consume_failure_insufficient_tokens(self):
        bucket = TokenBucket(capacity=5, refill_rate=0)
        assert bucket.consume(10) is False
        assert bucket.tokens == 5

    def test_refill_after_time(self):
        bucket = TokenBucket(capacity=10, refill_rate=10)
        bucket.consume(5)
        time.sleep(0.1)
        bucket._refill()
        assert bucket.tokens >= 5

    def test_bucket_cannot_exceed_capacity(self):
        bucket = TokenBucket(capacity=10, refill_rate=100)
        time.sleep(0.2)
        bucket._refill()
        assert bucket.tokens <= bucket.capacity


class TestRateLimiter:
    def test_rate_limiter_initialization(self):
        limiter = RateLimiter()
        assert limiter._buckets is not None

    def test_check_first_request_allowed(self):
        limiter = RateLimiter()
        result = limiter.check("test-key", rpm=60, tpm=100000, tokens=1)
        assert result is True

    def test_check_rate_limit_enforced(self):
        limiter = RateLimiter()
        limiter._buckets["limit-test"] = {}
        limiter._buckets["limit-test"]["rpm"] = TokenBucket(capacity=1, refill_rate=0)
        limiter._buckets["limit-test"]["tpm"] = TokenBucket(capacity=1, refill_rate=0)

        assert limiter.check("limit-test", rpm=60, tpm=100000, tokens=1) is True
        assert limiter.check("limit-test", rpm=60, tpm=100000, tokens=1) is False

    def test_different_keys_independent(self):
        limiter = RateLimiter()
        result1 = limiter.check("key1", rpm=60, tpm=100000, tokens=1)
        result2 = limiter.check("key2", rpm=60, tpm=100000, tokens=1)
        assert result1 is True
        assert result2 is True
