import itertools
import random

from paths import shortest_path


def reference(graph, nodes, start, goal):
    dist = {n: float("inf") for n in nodes}
    dist[start] = 0
    for _ in range(len(nodes)):
        for u, edges in graph.items():
            for v, w in edges.items():
                if dist[u] + w < dist[v]:
                    dist[v] = dist[u] + w
    return dist[goal]


def test_matches_bellman_ford_on_random_graphs():
    rng = random.Random(7)
    for _ in range(60):
        nodes = list(range(8))
        graph = {u: {} for u in nodes}
        for u, v in itertools.permutations(nodes, 2):
            if rng.random() < 0.3:
                graph[u][v] = rng.randint(0, 9)
        for goal in nodes:
            cost, path = shortest_path(graph, 0, goal)
            assert cost == reference(graph, nodes, 0, goal)
            if path:
                assert path[0] == 0 and path[-1] == goal
                assert sum(graph[a][b] for a, b in zip(path, path[1:])) == cost


def test_zero_weight_edges():
    g = {"s": {"a": 5, "b": 0}, "b": {"c": 0}, "c": {"a": 0}}
    assert shortest_path(g, "s", "a") == (0, ["s", "b", "c", "a"])
