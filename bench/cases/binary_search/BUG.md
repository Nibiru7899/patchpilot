Bug: `hi` is initialised to `len(a)` while the loop uses the inclusive condition `lo <= hi`, so `mid` can reach `len(a)` and raise IndexError (target larger than all elements, or empty list).
Fix: initialise `hi = len(a) - 1` in `search.py` (inclusive upper bound).
