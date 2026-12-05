Bug: `try_acquire` adds `elapsed * rate` tokens on every call but only advances `self._last` on success, so after a denied request the same elapsed interval is credited again on the next call (tokens are double-counted and polling clients get through early).
Fix: in `bucket.py`, set `self._last = now` immediately after refilling, unconditionally (before the success/failure check).
