from intervals import merge_intervals


def test_empty():
    assert merge_intervals([]) == []


def test_disjoint_intervals_unchanged():
    assert merge_intervals([(1, 2), (4, 5)]) == [(1, 2), (4, 5)]


def test_overlapping_intervals_merge():
    assert merge_intervals([(1, 3), (2, 6), (8, 10)]) == [(1, 6), (8, 10)]


def test_touching_intervals_merge():
    assert merge_intervals([(1, 4), (4, 5)]) == [(1, 5)]


def test_contained_interval_is_absorbed():
    assert merge_intervals([(1, 10), (2, 5)]) == [(1, 10)]


def test_unsorted_input_with_containment():
    assert merge_intervals([(12, 14), (5, 8), (1, 10)]) == [(1, 10), (12, 14)]
