import math

from paths import shortest_path


def test_line():
    g = {"a": {"b": 1}, "b": {"c": 2}}
    assert shortest_path(g, "a", "c") == (3, ["a", "b", "c"])


def test_start_is_goal():
    assert shortest_path({}, "a", "a") == (0, ["a"])


def test_unreachable():
    assert shortest_path({"a": {"b": 1}}, "a", "z") == (math.inf, [])


def test_cheaper_indirect_route():
    g = {"a": {"c": 10, "b": 1}, "b": {"c": 1}}
    assert shortest_path(g, "a", "c") == (2, ["a", "b", "c"])
