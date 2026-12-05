from tags import normalize_tags


def test_basic_cleanup_and_dedupe():
    assert normalize_tags(["  Python", "python", "Rust "]) == ["python", "rust"]


def test_blank_tags_dropped():
    assert normalize_tags(["", "   ", "Go"]) == ["go"]


def test_calls_are_independent():
    normalize_tags(["scala"])
    assert normalize_tags(["scala", "elm"]) == ["scala", "elm"]


def test_same_input_gives_same_output():
    first = normalize_tags(["Kotlin", "Swift"])
    second = normalize_tags(["Kotlin", "Swift"])
    assert first == second == ["kotlin", "swift"]


def test_explicit_seen_is_respected():
    assert normalize_tags(["java", "C"], seen=["java"]) == ["c"]
