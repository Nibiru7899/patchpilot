"""Token-bucket rate limiter with an injectable clock."""

import time


class TokenBucket:
    """Allows bursts of up to ``capacity`` requests, refilled at ``rate`` tokens/second."""

    def __init__(self, rate, capacity, clock=time.monotonic):
        if rate <= 0 or capacity <= 0:
            raise ValueError("rate and capacity must be positive")
        self.rate = rate
        self.capacity = capacity
        self._clock = clock
        self._tokens = float(capacity)
        self._last = clock()

    def try_acquire(self, n=1):
        """Take ``n`` tokens if available; return True on success, False otherwise."""
        now = self._clock()
        elapsed = now - self._last
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        if self._tokens >= n:
            self._tokens -= n
            self._last = now
            return True
        return False
