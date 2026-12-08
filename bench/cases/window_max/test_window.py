from window import window_max


def test_classic_example():
    assert window_max([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]


def test_k_larger_than_input():
    assert window_max([1, 2], 3) == []


def test_decreasing_values():
    assert window_max([9, 8, 7, 6, 5], 2) == [9, 8, 7, 6]
