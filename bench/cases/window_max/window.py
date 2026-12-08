"""Sliding-window maximum in O(n) using a monotonic deque."""

from collections import deque


def window_max(values, k):
    """Return the maximum of every contiguous window of size k, left to right."""
    if k <= 0:
        raise ValueError("k must be positive")
    if k > len(values):
        return []
    dq = deque()  # indices whose values are decreasing
    out = []
    for i, v in enumerate(values):
        while dq and dq[0] < i - k:
            dq.popleft()
        while dq and values[dq[-1]] <= v:
            dq.pop()
        dq.append(i)
        if i >= k - 1:
            out.append(values[dq[0]])
    return out
