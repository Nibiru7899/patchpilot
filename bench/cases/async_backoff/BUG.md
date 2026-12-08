Bug: `retry` calls `sleep(...)` without `await`. The coroutine object is discarded, so there is no backoff between attempts.
Fix: `await sleep(base_delay * 2**attempt)`.
