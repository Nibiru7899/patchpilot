from pathlib import Path

import pytest

from patchpilot.patch import Edit, PatchError, apply_edits, is_test_file, unified_diff


def write(root: Path, rel: str, text: str) -> Path:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    return p


def read(root: Path, rel: str) -> str:
    return (root / rel).read_text(encoding="utf-8")


def test_exact_match_edit(tmp_path):
    write(tmp_path, "pkg/calc.py", "def add(a, b):\n    return a - b\n")
    changed = apply_edits(
        tmp_path, [Edit(path="pkg/calc.py", search="return a - b", replace="return a + b")]
    )
    assert changed == ["pkg/calc.py"]
    assert read(tmp_path, "pkg/calc.py") == "def add(a, b):\n    return a + b\n"


def test_path_is_normalized(tmp_path):
    write(tmp_path, "pkg/calc.py", "x = 1\n")
    e = Edit(path=" .\\pkg\\calc.py ", search="x = 1", replace="x = 2")
    assert e.path == "pkg/calc.py"
    apply_edits(tmp_path, [e])
    assert read(tmp_path, "pkg/calc.py") == "x = 2\n"


def test_ambiguous_match_raises(tmp_path):
    original = "x = 1\ny = 2\nx = 1\n"
    write(tmp_path, "mod.py", original)
    with pytest.raises(PatchError, match="ambiguous"):
        apply_edits(tmp_path, [Edit(path="mod.py", search="x = 1", replace="x = 3")])
    assert read(tmp_path, "mod.py") == original


def test_search_not_found_raises(tmp_path):
    write(tmp_path, "mod.py", "x = 1\n")
    with pytest.raises(PatchError, match="not found"):
        apply_edits(tmp_path, [Edit(path="mod.py", search="z = 9", replace="z = 0")])


def test_missing_file_raises(tmp_path):
    with pytest.raises(PatchError, match="File not found"):
        apply_edits(tmp_path, [Edit(path="nope.py", search="a", replace="b")])


def test_fuzzy_indentation_tolerant_match_reindents(tmp_path):
    write(
        tmp_path,
        "mod.py",
        "class A:\n"
        "    def f(self, x):\n"
        "        if x > 0:\n"
        "            return x\n"
        "        return 0\n",
    )
    # Search is written without the class-level indentation; replacement likewise.
    search = "if x > 0:\n    return x\n"
    replace = "if x >= 0:\n    return x * 2\n"
    apply_edits(tmp_path, [Edit(path="mod.py", search=search, replace=replace)])
    assert read(tmp_path, "mod.py") == (
        "class A:\n"
        "    def f(self, x):\n"
        "        if x >= 0:\n"
        "            return x * 2\n"
        "        return 0\n"
    )


def test_fuzzy_match_dedents_when_search_overindented(tmp_path):
    write(tmp_path, "mod.py", "def f():\n    return 1\n")
    search = "        def f():\n            return 1"
    replace = "        def f():\n            return 2"
    apply_edits(tmp_path, [Edit(path="mod.py", search=search, replace=replace)])
    assert read(tmp_path, "mod.py") == "def f():\n    return 2\n"


def test_all_or_nothing(tmp_path):
    write(tmp_path, "a.py", "A = 1\n")
    write(tmp_path, "b.py", "B = 1\n")
    edits = [
        Edit(path="a.py", search="A = 1", replace="A = 2"),
        Edit(path="b.py", search="does not exist", replace="B = 2"),
    ]
    with pytest.raises(PatchError):
        apply_edits(tmp_path, edits)
    assert read(tmp_path, "a.py") == "A = 1\n"
    assert read(tmp_path, "b.py") == "B = 1\n"


def test_multiple_edits_same_file_are_sequential(tmp_path):
    write(tmp_path, "a.py", "A = 1\nB = 1\n")
    apply_edits(
        tmp_path,
        [
            Edit(path="a.py", search="A = 1", replace="A = 2"),
            Edit(path="a.py", search="B = 1", replace="B = 2"),
        ],
    )
    assert read(tmp_path, "a.py") == "A = 2\nB = 2\n"


@pytest.mark.parametrize(
    "rel", ["test_x.py", "pkg/test_x.py", "tests/x.py", "conftest.py", "pkg/x_test.py"]
)
def test_test_file_edits_refused(tmp_path, rel):
    assert is_test_file(rel)
    write(tmp_path, rel, "v = 1\n")
    with pytest.raises(PatchError, match="test files"):
        apply_edits(tmp_path, [Edit(path=rel, search="v = 1", replace="v = 2")])
    assert read(tmp_path, rel) == "v = 1\n"


def test_test_file_edits_allowed_with_flag(tmp_path):
    write(tmp_path, "tests/x.py", "v = 1\n")
    apply_edits(
        tmp_path, [Edit(path="tests/x.py", search="v = 1", replace="v = 2")], allow_test_edits=True
    )
    assert read(tmp_path, "tests/x.py") == "v = 2\n"


def test_non_test_files_not_flagged():
    assert not is_test_file("pkg/calc.py")
    assert not is_test_file("pkg/testing_utils.py")


@pytest.mark.parametrize("rel", ["../evil.py", "pkg/../../evil.py"])
def test_path_traversal_refused(tmp_path, rel):
    root = tmp_path / "repo"
    root.mkdir()
    with pytest.raises(PatchError, match="outside workspace"):
        apply_edits(root, [Edit(path=rel, search="", replace="print('pwned')\n")])
    assert not (tmp_path / "evil.py").exists()


def test_new_file_creation_with_empty_search(tmp_path):
    changed = apply_edits(
        tmp_path, [Edit(path="pkg/new_mod.py", search="", replace="def g():\n    return 42\n")]
    )
    assert changed == ["pkg/new_mod.py"]
    assert read(tmp_path, "pkg/new_mod.py") == "def g():\n    return 42\n"


def test_empty_search_on_existing_file_refused(tmp_path):
    write(tmp_path, "mod.py", "x = 1\n")
    with pytest.raises(PatchError, match="refusing to overwrite"):
        apply_edits(tmp_path, [Edit(path="mod.py", search="", replace="y = 2\n")])
    assert read(tmp_path, "mod.py") == "x = 1\n"


def test_unified_diff_headers(tmp_path):
    orig, new = tmp_path / "orig", tmp_path / "new"
    write(orig, "pkg/calc.py", "def add(a, b):\n    return a - b\n")
    write(new, "pkg/calc.py", "def add(a, b):\n    return a + b\n")
    write(new, "pkg/extra.py", "X = 1\n")
    diff = unified_diff(orig, new, ["pkg/calc.py", "pkg/extra.py"])
    assert "--- a/pkg/calc.py" in diff
    assert "+++ b/pkg/calc.py" in diff
    assert "-    return a - b" in diff
    assert "+    return a + b" in diff
    assert "+++ b/pkg/extra.py" in diff
    assert "+X = 1" in diff


def test_unified_diff_no_changes_is_empty(tmp_path):
    orig, new = tmp_path / "orig", tmp_path / "new"
    write(orig, "m.py", "x = 1\n")
    write(new, "m.py", "x = 1\n")
    assert unified_diff(orig, new, ["m.py"]) == ""
