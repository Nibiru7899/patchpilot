import random

from window import window_max


def test_matches_brute_force():
    rng = random.Random(11)
    for _ in range(300):
        n = rng.randint(1, 30)
        values = [rng.randint(-5, 5) for _ in range(n)]
        k = rng.randint(1, n)
        expected = [max(values[i : i + k]) for i in range(n - k + 1)]
        assert window_max(values, k) == expected


def test_k_one_is_identity():
    assert window_max([4, 2, 7], 1) == [4, 2, 7]


def test_peak_then_drop():
    assert window_max([5, 1, 1, 1], 2) == [5, 1, 1]
