# PatchPilot benchmark cases

Each folder is a standalone Python project with exactly one seeded bug. In the two cross-file cases the failing tests import a different module than the one that holds the bug, so the agent has to localize through the import graph. Run the tests from inside the case folder:

```
python -m pytest -q -p no:cacheprovider
```

Some tests fail on the buggy code. Fixing the source (never the tests) makes all of them pass. `BUG.md` in each case records the bug and the expected fix. It is ground truth for humans and must not be shown to the repair tool.

| Case | Source | Bug category | Difficulty |
|------|--------|--------------|------------|
| `binary_search` | `search.py` | Off-by-one / boundary error | Easy |
| `mutable_default` | `tags.py` | Mutable default argument (state leaks across calls) | Easy |
| `interval_merge` | `intervals.py` | Incorrect merge logic (contained intervals) | Medium |
| `roman_numerals` | `roman.py` | Off-by-one in look-ahead (trailing subtractive pair) | Medium |
| `lru_cache` | `lru.py` | Wrong eviction policy (API default misuse: `OrderedDict.popitem()`) | Medium |
| `token_bucket` | `bucket.py` | Stateful timing logic (refill timestamp not advanced on denial) | Hard |
| `semver_compare` | `versions.py` | Version parts compared as strings | Easy |
| `csv_quoting` | `csvline.py` | Parser state: escaped `""` inside a quoted field | Medium |
| `topo_cycle` | `deps.py` | Missing error path: cycle returns a partial order | Medium |
| `async_backoff` | `retry.py` | Async: backoff coroutine never awaited | Medium |
| `utf8_truncate` | `textutil.py` | Encoding: characters measured instead of UTF-8 bytes | Medium |
| `tz_dedupe` | `events.py` | Datetime: UTC offset overwritten instead of converted | Medium |
| `deep_merge` | `config.py` | Aliasing: nested dicts of the input mutated | Medium |
| `window_max` | `window.py` | Off-by-one in monotonic-deque expiry | Medium |
| `dijkstra` | `paths.py` | Algorithm: node finalized on push, not on pop | Hard |
| `inventory_rollback` | `inventory.py` | Exception safety: partial reservation on failure | Hard |
| `money_rounding` | `money.py` (tests hit `cart.py`) | Cross-file: float `round()` instead of Decimal half-up | Hard |
| `percentile_report` | `stats.py` (tests hit `report.py`) | Cross-file: interpolation rank uses `n` not `n - 1` | Hard |
