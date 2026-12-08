"""Retry an async operation with exponential backoff."""

import asyncio


async def retry(op, attempts=3, base_delay=0.1, retry_on=(Exception,), sleep=asyncio.sleep):
    """Await ``op()`` until it succeeds, at most ``attempts`` times.

    Between attempts wait base_delay, 2*base_delay, 4*base_delay, ... seconds.
    Exceptions not listed in ``retry_on`` propagate immediately. After the last
    failed attempt the last exception is re-raised.
    """
    if attempts < 1:
        raise ValueError("attempts must be >= 1")
    for attempt in range(attempts):
        try:
            return await op()
        except retry_on:
            if attempt == attempts - 1:
                raise
            sleep(base_delay * 2**attempt)
