import copy
import random

from tags import normalize_tags


def _reference(raw_tags):
    out = []
    for tag in raw_tags:
        cleaned = tag.strip().lower()
        if cleaned and cleaned not in out:
            out.append(cleaned)
    return out


def test_repeated_calls_with_unique_tag():
    for _ in range(3):
        assert normalize_tags(["  Hidden-Unique-Tag-7f3 "]) == ["hidden-unique-tag-7f3"]


def test_defaults_are_not_mutated():
    before = copy.deepcopy(normalize_tags.__defaults__)
    normalize_tags(["zeta-hidden", "eta-hidden"])
    normalize_tags(["theta-hidden"])
    assert normalize_tags.__defaults__ == before


def test_explicit_seen_does_not_leak_into_default_calls():
    assert normalize_tags(["kiwi-hidden"], seen=["kiwi-hidden"]) == []
    assert normalize_tags(["kiwi-hidden"]) == ["kiwi-hidden"]
    assert normalize_tags(["kiwi-hidden"]) == ["kiwi-hidden"]


def test_dedupe_within_call_with_explicit_seen():
    assert normalize_tags(["a1", "A1 ", "b1", "c1"], seen=["c1"]) == ["a1", "b1"]


def test_separate_explicit_seen_lists_are_independent():
    assert normalize_tags(["Go", "Rust"], seen=["go"]) == ["rust"]
    assert normalize_tags(["Go", "Rust"], seen=["rust"]) == ["go"]


def test_whitespace_variants():
    tags = ["\tTagX\n", "TAGX", " tagx  ", "\n"]
    assert normalize_tags(tags) == ["tagx"]
    assert normalize_tags(tags) == ["tagx"]


def test_many_calls_match_reference():
    rng = random.Random(7)
    pool = ["alpha", "Beta", " gamma ", "DELTA", "", "  ", "beta", "Alpha "]
    for _ in range(50):
        raw = [rng.choice(pool) for _ in range(rng.randint(0, 6))]
        assert normalize_tags(raw) == _reference(raw), raw
