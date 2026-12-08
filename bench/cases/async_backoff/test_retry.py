import asyncio

import pytest

from retry import retry


class Flaky:
    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    async def __call__(self):
        self.calls += 1
        if self.calls <= self.failures:
            raise ConnectionError("boom")
        return "ok"


def run(coro):
    return asyncio.run(coro)


def test_success_first_try():
    op = Flaky(0)
    assert run(retry(op)) == "ok"
    assert op.calls == 1


def test_gives_up_after_attempts():
    op = Flaky(10)
    with pytest.raises(ConnectionError):
        run(retry(op, attempts=3, base_delay=0))
    assert op.calls == 3


def test_backoff_delays_are_exponential():
    delays = []

    async def fake_sleep(d):
        delays.append(d)

    op = Flaky(3)
    assert run(retry(op, attempts=4, base_delay=0.5, sleep=fake_sleep)) == "ok"
    assert delays == [0.5, 1.0, 2.0]
