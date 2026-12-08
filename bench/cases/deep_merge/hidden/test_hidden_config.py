import copy

from config import deep_merge


DEFAULTS = {"a": {"b": {"c": 1, "d": 2}, "e": 3}, "f": 4}


def test_three_levels_no_mutation():
    base = copy.deepcopy(DEFAULTS)
    out = deep_merge(base, {"a": {"b": {"c": 100}}})
    assert out["a"]["b"] == {"c": 100, "d": 2}
    assert base == DEFAULTS


def test_two_merges_from_same_base_are_independent():
    base = copy.deepcopy(DEFAULTS)
    staging = deep_merge(base, {"a": {"b": {"c": "staging"}}})
    prod = deep_merge(base, {"a": {"e": "prod"}})
    assert staging["a"]["b"]["c"] == "staging"
    assert prod["a"]["b"]["c"] == 1
    assert prod["a"]["e"] == "prod"


def test_type_changes():
    assert deep_merge({"x": {"y": 1}}, {"x": 5}) == {"x": 5}
    assert deep_merge({"x": 5}, {"x": {"y": 1}}) == {"x": {"y": 1}}
