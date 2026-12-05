Bug: on overflow `put` calls `self._data.popitem()`, whose default `last=True` removes the MOST recently used entry instead of the least recently used one.
Fix: use `self._data.popitem(last=False)` in `lru.py`.
