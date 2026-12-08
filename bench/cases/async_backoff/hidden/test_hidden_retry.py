import asyncio
import time

import pytest

from retry import retry


def test_real_sleep_actually_waits():
    calls = []

    async def op():
        calls.append(time.perf_counter())
        if len(calls) < 3:
            raise TimeoutError
        return 7

    assert asyncio.run(retry(op, attempts=3, base_delay=0.05)) == 7
    assert calls[1] - calls[0] >= 0.045
    assert calls[2] - calls[1] >= 0.095


def test_non_retryable_error_propagates_without_sleeping():
    delays = []

    async def fake_sleep(d):
        delays.append(d)

    async def op():
        raise KeyError("nope")

    with pytest.raises(KeyError):
        asyncio.run(retry(op, retry_on=(ConnectionError,), sleep=fake_sleep))
    assert delays == []


def test_no_sleep_after_final_failure():
    delays = []

    async def fake_sleep(d):
        delays.append(d)

    async def op():
        raise ConnectionError

    with pytest.raises(ConnectionError):
        asyncio.run(retry(op, attempts=2, base_delay=1, sleep=fake_sleep))
    assert delays == [1]
