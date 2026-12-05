Bug: when an interval overlaps the previous one, the merged end is overwritten with `last[1] = end`, so an interval fully contained in the previous one shrinks it (e.g. (1,10)+(2,5) -> (1,5)).
Fix: extend with `last[1] = max(last[1], end)` in `intervals.py`.
