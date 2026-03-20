from collections import defaultdict
from datetime import datetime, timedelta
import threading


class TokenBucket:
    def __init__(self, capacity: int, refill_rate: float):
        self.capacity = capacity
        self.refill_rate = refill_rate
        self.tokens = capacity
        self.last_refill = datetime.utcnow()
        self.lock = threading.Lock()

    def consume(self, tokens: int) -> bool:
        with self.lock:
            self._refill()
            if self.tokens >= tokens:
                self.tokens -= tokens
                return True
            return False

    def _refill(self):
        now = datetime.utcnow()
        elapsed = (now - self.last_refill).total_seconds()
        self.tokens = min(self.capacity, self.tokens + elapsed * self.refill_rate)
        self.last_refill = now


class RateLimiter:
    def __init__(self):
        self._buckets = defaultdict(dict)
        self._lock = threading.Lock()

    def _get_bucket(self, key_id: str, bucket_type: str) -> TokenBucket:
        with self._lock:
            if key_id not in self._buckets:
                self._buckets[key_id] = {}
            if bucket_type not in self._buckets[key_id]:
                if bucket_type == "rpm":
                    self._buckets[key_id][bucket_type] = TokenBucket(capacity=60, refill_rate=60)
                else:
                    self._buckets[key_id][bucket_type] = TokenBucket(capacity=100000, refill_rate=100000)
            return self._buckets[key_id][bucket_type]

    def check(self, key_id: str, rpm: int, tpm: int, tokens: int = 1) -> bool:
        rpm_bucket = self._get_bucket(key_id, "rpm")
        tpm_bucket = self._get_bucket(key_id, "tpm")

        if not rpm_bucket.consume(1):
            return False
        if not tpm_bucket.consume(tokens):
            return False
        return True
