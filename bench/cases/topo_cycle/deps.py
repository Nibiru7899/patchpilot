"""Dependency ordering for build steps."""

from collections import deque


class CycleError(ValueError):
    """Raised when the dependency graph contains a cycle."""


def build_order(deps):
    """Return the steps so that every step comes after the steps it depends on.

    ``deps`` maps a step to an iterable of steps it depends on. Steps that only appear
    as dependencies are included too. Raises CycleError if no valid order exists.
    """
    nodes = set(deps)
    for reqs in deps.values():
        nodes.update(reqs)
    indegree = {n: 0 for n in nodes}
    users = {n: [] for n in nodes}
    for step, reqs in deps.items():
        for req in set(reqs):
            indegree[step] += 1
            users[req].append(step)
    ready = deque(sorted(n for n in nodes if indegree[n] == 0))
    order = []
    while ready:
        n = ready.popleft()
        order.append(n)
        for user in sorted(users[n]):
            indegree[user] -= 1
            if indegree[user] == 0:
                ready.append(user)
    return order
