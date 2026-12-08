"""Small statistics helpers."""

import math


def percentile(values, q):
    """Return the q-th percentile (0 <= q <= 100) of ``values``.

    Uses linear interpolation between closest ranks, the same method as numpy's default.
    """
    if not values:
        raise ValueError("percentile of empty data")
    if not 0 <= q <= 100:
        raise ValueError("q must be between 0 and 100")
    data = sorted(values)
    pos = len(data) * q / 100
    lo = math.floor(pos)
    hi = min(lo + 1, len(data) - 1)
    lo = min(lo, len(data) - 1)
    return data[lo] + (data[hi] - data[lo]) * (pos - lo)
