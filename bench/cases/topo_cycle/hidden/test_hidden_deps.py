import pytest

from deps import CycleError, build_order


def test_cycle_hidden_behind_valid_steps():
    deps = {"ok1": [], "ok2": ["ok1"], "x": ["y"], "y": ["z"], "z": ["x"], "w": ["x"]}
    with pytest.raises(CycleError):
        build_order(deps)


def test_cycle_error_is_value_error():
    with pytest.raises(ValueError):
        build_order({"p": ["q"], "q": ["p"]})


def test_duplicate_dependencies_are_not_a_cycle():
    assert build_order({"b": ["a", "a", "a"]}) == ["a", "b"]


def test_empty_graph():
    assert build_order({}) == []


def test_long_chain():
    deps = {f"s{i:04d}": [f"s{i - 1:04d}"] for i in range(1, 500)}
    assert build_order(deps) == [f"s{i:04d}" for i in range(500)]
