import pytest

from deps import CycleError, build_order


def assert_valid(deps, order):
    pos = {s: i for i, s in enumerate(order)}
    assert len(pos) == len(order)
    for step, reqs in deps.items():
        for r in reqs:
            assert pos[r] < pos[step]


def test_chain():
    assert build_order({"b": ["a"], "c": ["b"]}) == ["a", "b", "c"]


def test_diamond_is_valid():
    deps = {"app": ["lib", "util"], "lib": ["core"], "util": ["core"]}
    order = build_order(deps)
    assert set(order) == {"app", "lib", "util", "core"}
    assert_valid(deps, order)


def test_two_node_cycle_raises():
    with pytest.raises(CycleError):
        build_order({"a": ["b"], "b": ["a"]})


def test_self_dependency_raises():
    with pytest.raises(CycleError):
        build_order({"a": ["a"]})
