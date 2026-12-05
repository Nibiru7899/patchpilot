import random

from intervals import merge_intervals


def _reference(intervals):
    """Independent fixpoint merge: repeatedly fuse any two overlapping/touching intervals."""
    ivs = [tuple(iv) for iv in intervals]
    changed = True
    while changed:
        changed = False
        for i in range(len(ivs)):
            for j in range(i + 1, len(ivs)):
                (a, b), (c, d) = ivs[i], ivs[j]
                if a <= d and c <= b:
                    ivs[i] = (min(a, c), max(b, d))
                    del ivs[j]
                    changed = True
                    break
            if changed:
                break
    return sorted(ivs)


def test_several_contained_intervals_in_a_row():
    assert merge_intervals([(1, 10), (2, 3), (4, 5), (11, 12)]) == [(1, 10), (11, 12)]


def test_containment_then_overlap_with_outer_end():
    assert merge_intervals([(1, 10), (2, 3), (9, 12)]) == [(1, 12)]


def test_same_start_different_ends_either_order():
    assert merge_intervals([(1, 8), (1, 3)]) == [(1, 8)]
    assert merge_intervals([(1, 3), (1, 8)]) == [(1, 8)]
    assert merge_intervals([(3, 7), (3, 7)]) == [(3, 7)]


def test_negative_and_point_intervals():
    assert merge_intervals([(-5, -1), (-3, -2), (0, 0), (0, 2)]) == [(-5, -1), (0, 2)]


def test_float_containment():
    assert merge_intervals([(0.5, 4.5), (1.0, 2.0), (5.0, 6.0)]) == [(0.5, 4.5), (5.0, 6.0)]


def test_generator_of_lists_input_not_mutated():
    data = [[1, 5], [2, 3], [7, 9]]
    assert merge_intervals(iter(data)) == [(1, 5), (7, 9)]
    assert data == [[1, 5], [2, 3], [7, 9]]


def test_matches_reference_on_random_inputs():
    rng = random.Random(1234)
    for _ in range(300):
        ivs = []
        for _ in range(rng.randint(0, 8)):
            s = rng.randint(-20, 20)
            ivs.append((s, s + rng.randint(0, 15)))
        assert merge_intervals(ivs) == _reference(ivs), ivs
