"""Isolated workspaces: copy a repo to a temp dir and run its test suite with a timeout."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

IGNORE = shutil.ignore_patterns(
    ".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules", "*.pyc", ".mypy_cache"
)

DEFAULT_TEST_CMD = f'"{sys.executable}" -m pytest -q --tb=short -p no:cacheprovider'

_SUMMARY = re.compile(r"(\d+) (passed|failed|errors?|xfailed|xpassed|skipped)")


@dataclass(frozen=True)
class TestResult:
    passed: int
    failed: int
    errors: int
    returncode: int
    output: str
    duration_s: float
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and self.failed == 0 and self.errors == 0 and not self.timed_out

    @property
    def badness(self) -> int:
        """Lower is better. A suite that cannot even be collected is worse than any failing run."""
        if self.timed_out:
            return 10**6
        if self.returncode != 0 and self.passed == 0 and self.failed == 0 and self.errors == 0:
            return 10**5  # collection/syntax error: nothing ran
        return self.failed + self.errors

    def summary(self) -> str:
        if self.timed_out:
            return "TIMEOUT"
        return f"{self.passed} passed, {self.failed} failed, {self.errors} errors"


def parse_pytest_output(output: str) -> tuple[int, int, int]:
    counts = {"passed": 0, "failed": 0, "errors": 0}
    tail = "\n".join(output.strip().splitlines()[-5:])
    for n, kind in _SUMMARY.findall(tail):
        if kind in ("error", "errors"):
            counts["errors"] += int(n)
        elif kind in counts:
            counts[kind] += int(n)
    return counts["passed"], counts["failed"], counts["errors"]


def _kill_tree(proc: subprocess.Popen) -> None:
    """Kill a process and all of its descendants."""
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=10,
            )
        else:
            import signal

            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


class Workspace:
    """A disposable copy of a repository. Use as a context manager to guarantee cleanup."""

    def __init__(self, source: Path, root: Path | None = None, exclude: tuple[str, ...] = ()) -> None:
        self.source = Path(source).resolve()
        self._tmp = Path(tempfile.mkdtemp(prefix="patchpilot-", dir=root))
        self.path = self._tmp / "repo"
        extra = shutil.ignore_patterns(*exclude) if exclude else None

        def ignore(d: str, names: list[str]) -> set[str]:
            out = set(IGNORE(d, names))
            if extra is not None and Path(d).resolve() == self.source:
                out |= set(extra(d, names))  # exclusions apply at the repo root only
            return out

        shutil.copytree(self.source, self.path, ignore=ignore)

    def clone(self) -> Workspace:
        return Workspace(self.path, root=self._tmp.parent)

    def run_tests(self, command: str = DEFAULT_TEST_CMD, timeout_s: float = 120.0) -> TestResult:
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
        start = time.perf_counter()
        # Run in its own process group so that on timeout we can kill the whole tree:
        # with shell=True, killing only the shell leaves the test process alive holding
        # the output pipes, and communicate() would block until it exits (possibly never).
        group_kw: dict = (
            {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP}
            if os.name == "nt"
            else {"start_new_session": True}
        )
        proc = subprocess.Popen(
            command,
            shell=True,
            cwd=self.path,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            **group_kw,
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            _kill_tree(proc)
            try:
                out, _ = proc.communicate(timeout=5)
            except subprocess.TimeoutExpired:
                out = ""
            return TestResult(0, 0, 0, -1, out or "", time.perf_counter() - start, timed_out=True)
        output = (stdout or "") + (stderr or "")
        passed, failed, errors = parse_pytest_output(output)
        return TestResult(passed, failed, errors, proc.returncode, output, time.perf_counter() - start)

    def cleanup(self) -> None:
        shutil.rmtree(self._tmp, ignore_errors=True)

    def __enter__(self) -> Workspace:
        return self

    def __exit__(self, *exc: object) -> None:
        self.cleanup()
