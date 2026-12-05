from bucket import TokenBucket


class FakeClock:
    def __init__(self, now=0.0):
        self.now = now

    def __call__(self):
        return self.now


def test_repeated_calls_at_same_instant_create_no_tokens():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=1, clock=clock)
    assert bucket.try_acquire() is True
    assert not any(bucket.try_acquire() for _ in range(20))
    clock.now = 0.5
    assert not any(bucket.try_acquire() for _ in range(20))


def test_polling_with_non_unit_rate():
    clock = FakeClock()
    bucket = TokenBucket(rate=4, capacity=1, clock=clock)
    assert bucket.try_acquire() is True
    granted_at = None
    for step in range(1, 17):
        clock.now = step * 0.0625
        if bucket.try_acquire():
            granted_at = clock.now
            break
    assert granted_at == 0.25


def test_fractional_rate_polling():
    clock = FakeClock()
    bucket = TokenBucket(rate=0.5, capacity=1, clock=clock)
    assert bucket.try_acquire() is True
    granted_at = None
    for step in range(1, 9):
        clock.now = step * 0.5
        if bucket.try_acquire():
            granted_at = clock.now
            break
    assert granted_at == 2.0


def test_denials_then_exact_refill_with_larger_capacity():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=5, clock=clock)
    assert all(bucket.try_acquire() for _ in range(5))
    clock.now = 0.5
    assert bucket.try_acquire() is False
    clock.now = 0.875
    assert bucket.try_acquire() is False
    clock.now = 1.0
    assert bucket.try_acquire() is True
    assert bucket.try_acquire() is False


def test_multi_token_requests_after_denials():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=10, clock=clock)
    assert bucket.try_acquire(10) is True
    clock.now = 3.0
    assert bucket.try_acquire(5) is False
    clock.now = 4.0
    assert bucket.try_acquire(5) is False
    clock.now = 5.0
    assert bucket.try_acquire(5) is True
    assert bucket.try_acquire(1) is False


def test_denial_keeps_partial_refill_and_cap():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=2, clock=clock)
    assert bucket.try_acquire(3) is False  # more than capacity: denied, nothing consumed
    assert bucket.try_acquire(2) is True
    clock.now = 0.5
    assert bucket.try_acquire() is False
    clock.now = 1.0
    assert bucket.try_acquire() is True  # 0.5 + 0.5 accumulated across the denial
    clock.now = 50.0
    assert bucket.try_acquire(3) is False
    assert [bucket.try_acquire() for _ in range(3)] == [True, True, False]


def test_throughput_bound_under_frequent_polling():
    clock = FakeClock()
    bucket = TokenBucket(rate=1, capacity=1, clock=clock)
    grants = []
    for step in range(0, 81):  # 0.0 .. 10.0 in 0.125s steps
        clock.now = step * 0.125
        if bucket.try_acquire():
            grants.append(clock.now)
    assert grants == [float(t) for t in range(11)]
