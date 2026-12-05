"""Merge overlapping closed intervals."""


def merge_intervals(intervals):
    """Merge overlapping or touching closed intervals.

    Accepts an iterable of ``(start, end)`` pairs in any order and returns a
    sorted list of disjoint ``(start, end)`` tuples.
    """
    ordered = sorted(intervals, key=lambda iv: iv[0])
    if not ordered:
        return []

    merged = [list(ordered[0])]
    for start, end in ordered[1:]:
        last = merged[-1]
        if start <= last[1]:
            last[1] = end
        else:
            merged.append([start, end])
    return [tuple(iv) for iv in merged]
