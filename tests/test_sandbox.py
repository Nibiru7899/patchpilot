import sys
import time
from pathlib import Path

import pytest

from patchpilot import sandbox
from patchpilot.sandbox import DEFAULT_TEST_CMD, Workspace, parse_pytest_output


# ---------------------------------------------------------------- parse_pytest_output


@pytest.mark.parametrize(
    "output, expected",
    [
        ("======= 1 failed, 3 passed in 0.1s =======", (3, 1, 0)),
        ("2 errors in 0.05s", (0, 0, 2)),
        ("5 passed in 0.02s", (5, 0, 0)),
        ("1 failed, 2 passed, 1 error in 0.3s", (2, 1, 1)),
        ("3 passed, 1 skipped, 2 warnings in 0.1s", (3, 0, 0)),
        ("no tests ran in 0.01s", (0, 0, 0)),
        ("", (0, 0, 0)),
    ],
)
def test_parse_pytest_output(output, expected):
    assert parse_pytest_output(output) == expected


def test_parse_pytest_output_only_reads_tail():
    noise = "assert 99 passed == 1\n" + "\n".join(f"line {i}" for i in range(20))
    assert parse_pytest_output(noise + "\n1 failed, 3 passed in 0.1s") == (3, 1, 0)


# ---------------------------------------------------------------- TestResult


def make(passed=0, failed=0, errors=0, rc=0, timed_out=False) -> sandbox.TestResult:
    return sandbox.TestResult(passed, failed, errors, rc, "", 0.0, timed_out=timed_out)


def test_result_ok_semantics():
    assert make(passed=3).ok
    assert not make(passed=3, failed=1, rc=1).ok
    assert not make(passed=3, errors=1, rc=1).ok
    assert not make(passed=3, rc=2).ok  # non-zero rc even with no failures
    assert not make(passed=3, timed_out=True).ok


def test_result_badness_ordering():
    clean = make(passed=5)
    one_fail = make(passed=4, failed=1, rc=1)
    many_fail = make(passed=1, failed=2, errors=2, rc=1)
    collection_error = make(rc=2)
    timeout = make(rc=-1, timed_out=True)
    assert clean.badness == 0
    assert one_fail.badness == 1
    assert many_fail.badness == 4
    assert collection_error.badness == 10**5
    assert timeout.badness == 10**6
    assert (
        clean.badness
        < one_fail.badness
        < many_fail.badness
        < collection_error.badness
        < timeout.badness
    )


def test_result_summary():
    assert make(passed=2, failed=1, rc=1).summary() == "2 passed, 1 failed, 0 errors"
    assert make(timed_out=True).summary() == "TIMEOUT"


# ---------------------------------------------------------------- Workspace


def make_project(root: Path, *, broken: bool) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    op = "-" if broken else "+"
    (root / "calc.py").write_text(f"def add(a, b):\n    return a {op} b\n", encoding="utf-8")
    (root / "test_calc.py").write_text(
        "from calc import add\n\n"
        "def test_add():\n    assert add(2, 3) == 5\n\n"
        "def test_zero():\n    assert add(0, 0) == 0\n\n"
        "def test_neg():\n    assert add(-1, 1) == 0\n",
        encoding="utf-8",
    )
    return root


def test_workspace_copies_and_ignores(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    (src / ".git").mkdir()
    (src / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (src / "__pycache__").mkdir()
    (src / "__pycache__" / "calc.cpython-312.pyc").write_bytes(b"\0")
    (src / "sub").mkdir()
    (src / "sub" / "stray.pyc").write_bytes(b"\0")
    (src / "sub" / "keep.py").write_text("X = 1\n")

    with Workspace(src, root=tmp_path) as ws:
        assert ws.path.is_dir()
        assert ws.path != src
        assert (ws.path / "calc.py").read_text() == (src / "calc.py").read_text()
        assert (ws.path / "sub" / "keep.py").exists()
        assert not (ws.path / ".git").exists()
        assert not (ws.path / "__pycache__").exists()
        assert not (ws.path / "sub" / "stray.pyc").exists()
        # Edits in the workspace don't touch the source.
        (ws.path / "calc.py").write_text("broken = True\n")
    assert (src / "calc.py").read_text().startswith("def add")


def test_workspace_exclude_applies_at_root_only(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    (src / "data").mkdir()
    (src / "pkg" / "data").mkdir(parents=True)
    (src / "pkg" / "data" / "f.txt").write_text("x")
    with Workspace(src, root=tmp_path, exclude=("data",)) as ws:
        assert not (ws.path / "data").exists()
        assert (ws.path / "pkg" / "data" / "f.txt").exists()


def test_run_tests_passing_project(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    with Workspace(src, root=tmp_path) as ws:
        res = ws.run_tests(DEFAULT_TEST_CMD, timeout_s=60)
    assert (res.passed, res.failed, res.errors) == (3, 0, 0), res.output
    assert res.returncode == 0
    assert res.ok
    assert res.badness == 0
    assert not res.timed_out


def test_run_tests_failing_project(tmp_path):
    src = make_project(tmp_path / "src", broken=True)
    with Workspace(src, root=tmp_path) as ws:
        res = ws.run_tests(DEFAULT_TEST_CMD, timeout_s=60)
    # add(2,3)=-1 fails, add(0,0)=0 passes, add(-1,1)=-2 fails
    assert (res.passed, res.failed, res.errors) == (1, 2, 0), res.output
    assert res.returncode != 0
    assert not res.ok
    assert res.badness == 2


def test_run_tests_collection_error(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    (src / "calc.py").write_text("def add(a, b)\n    return a + b\n")  # SyntaxError
    with Workspace(src, root=tmp_path) as ws:
        res = ws.run_tests(DEFAULT_TEST_CMD, timeout_s=60)
    assert not res.ok
    assert res.errors >= 1 or res.badness == 10**5, res.output


def test_run_tests_timeout(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    cmd = f'"{sys.executable}" -c "import time; time.sleep(5)"'
    with Workspace(src, root=tmp_path) as ws:
        t0 = time.perf_counter()
        res = ws.run_tests(cmd, timeout_s=0.5)
        elapsed = time.perf_counter() - t0
    assert res.timed_out
    assert res.returncode == -1
    assert not res.ok
    assert res.summary() == "TIMEOUT"
    assert res.badness == 10**6
    assert elapsed < 4.0, f"timeout not enforced promptly ({elapsed:.1f}s)"


def test_clone_is_independent(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    with Workspace(src, root=tmp_path) as ws:
        (ws.path / "calc.py").write_text("X = 1\n")
        child = ws.clone()
        try:
            assert (child.path / "calc.py").read_text() == "X = 1\n"
            (child.path / "calc.py").write_text("X = 2\n")
            assert (ws.path / "calc.py").read_text() == "X = 1\n"
        finally:
            child.cleanup()
        assert not child._tmp.exists()


def test_cleanup_removes_temp_dir(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    ws = Workspace(src, root=tmp_path)
    tmp = ws._tmp
    assert tmp.exists() and ws.path.exists()
    ws.cleanup()
    assert not tmp.exists()


def test_context_manager_cleans_up_on_exception(tmp_path):
    src = make_project(tmp_path / "src", broken=False)
    with pytest.raises(RuntimeError):
        with Workspace(src, root=tmp_path) as ws:
            tmp = ws._tmp
            raise RuntimeError("boom")
    assert not tmp.exists()
