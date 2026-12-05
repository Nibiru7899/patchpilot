# PatchPilot benchmark cases

Each folder is a standalone Python project with exactly one seeded bug. Run the tests from inside the case folder:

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
