import math
import random

from report import latency_summary, slo_breached
from stats import percentile


def reference(values, q):
    data = sorted(values)
    pos = (len(data) - 1) * q / 100
    lo, hi = math.floor(pos), math.ceil(pos)
    return data[lo] + (data[hi] - data[lo]) * (pos - lo)


def test_matches_reference():
    rng = random.Random(3)
    for n in (1, 2, 3, 7, 20, 101):
        values = [rng.uniform(0, 500) for _ in range(n)]
        for q in (0, 1, 25, 50, 90, 95, 99, 100):
            assert math.isclose(percentile(values, q), reference(values, q))


def test_min_and_max():
    assert percentile([5, 1, 9], 0) == 1
    assert percentile([5, 1, 9], 100) == 9


def test_odd_median():
    assert latency_summary([3, 1, 2])["p50"] == 2


def test_slo_breached_above():
    assert slo_breached([10, 20, 30, 40], 38.4) is True
