Bug: `normalize_tags(raw_tags, seen=[])` uses a mutable default list, so tags seen in one call leak into later calls and get wrongly filtered out.
Fix: default `seen=None` and create a fresh collection per call in `tags.py` (e.g. `seen = list(seen) if seen is not None else []`).
