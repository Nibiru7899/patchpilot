"""Binary search over a sorted sequence."""


def binary_search(a, target):
    """Return the index of ``target`` in the sorted sequence ``a``, or -1 if absent."""
    lo, hi = 0, len(a)
    while lo <= hi:
        mid = (lo + hi) // 2
        if a[mid] == target:
            return mid
        elif a[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
    return -1
