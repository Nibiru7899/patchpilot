"""Shortest paths on a weighted directed graph."""

import heapq


def shortest_path(graph, start, goal):
    """Return (cost, path) of the cheapest route from start to goal, or (inf, []) if none.

    ``graph`` maps a node to a dict {neighbour: non-negative edge weight}.
    """
    dist = {start: 0}
    prev = {}
    visited = {start}
    heap = [(0, start)]
    while heap:
        d, node = heapq.heappop(heap)
        if node == goal:
            break
        for nxt, w in graph.get(node, {}).items():
            if nxt in visited:
                continue
            visited.add(nxt)
            nd = d + w
            dist[nxt] = nd
            prev[nxt] = node
            heapq.heappush(heap, (nd, nxt))
    if goal not in dist:
        return float("inf"), []
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return dist[goal], path[::-1]
