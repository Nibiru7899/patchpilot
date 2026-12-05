from bucket import TokenBucket


class FakeClock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def test_starts_full_then_denies():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=3, clock=clock)
    assert [bucket.try_acquire() for _ in range(3)] == [True, True, True]
    assert bucket.try_acquire() is False


def test_refills_over_time():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=2, clock=clock)
    assert bucket.try_acquire(2) is True
    clock.now = 1.0
    assert bucket.try_acquire() is True
    assert bucket.try_acquire() is False


def test_refill_capped_at_capacity():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=2, clock=clock)
    clock.now = 100.0
    assert [bucket.try_acquire() for _ in range(3)] == [True, True, False]


def test_failed_attempt_does_not_create_tokens():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=1, clock=clock)
    assert bucket.try_acquire() is True
    clock.now = 0.5
    assert bucket.try_acquire() is False
    clock.now = 0.75
    assert bucket.try_acquire() is False


def test_polling_succeeds_exactly_when_token_refilled():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=1, clock=clock)
    assert bucket.try_acquire() is True
    granted_at = None
    for step in range(1, 9):
        clock.now = step * 0.25
        if bucket.try_acquire():
            granted_at = clock.now
            break
    assert granted_at == 1.0
