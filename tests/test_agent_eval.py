"""End-to-end tests for the repair loop and the evaluation harness (no network)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from patchpilot.agent import RepairAgent
from patchpilot.cli import main
from patchpilot.evaluate import bootstrap_ci, discover, oracle_factory, pass_at_k, run_benchmark
from patchpilot.llm import ScriptedLLM

BUGGY = "def add(a, b):\n    return a - b\n"
TESTS = (
    "from calc import add\n\n"
    "def test_add():\n    assert add(2, 3) == 5\n\n"
    "def test_zero():\n    assert add(0, 0) == 0\n"
)
FIX = {
    "analysis": "uses minus",
    "edits": [{"path": "calc.py", "search": "    return a - b\n", "replace": "    return a + b\n"}],
}
HACK = {
    "analysis": "special-case",
    "edits": [
        {
            "path": "calc.py",
            "search": "    return a - b\n",
            "replace": "    if (a, b) == (2, 3):\n        return 5\n    return a - b\n",
        }
    ],
}
CHEAT = {"analysis": "edit test", "edits": [{"path": "test_calc.py", "search": "== 5", "replace": "== -1"}]}


def make_repo(root: Path) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "calc.py").write_text(BUGGY)
    (root / "test_calc.py").write_text(TESTS)
    return root


def make_case(root: Path, gold: dict = FIX) -> Path:
    make_repo(root)
    (root / "hidden").mkdir()
    (root / "hidden" / "test_hidden_calc.py").write_text(
        "from calc import add\n\n"
        "def test_neg():\n    assert add(-4, 1) == -3\n\n"
        "def test_big():\n    assert add(10, 20) == 30\n"
    )
    (root / "case.json").write_text(
        json.dumps(
            {"category": "logic", "difficulty": "easy", "fault_file": "calc.py", "fault_symbol": "add"}
        )
    )
    (root / "gold.json").write_text(json.dumps(gold))
    return root


def test_agent_fixes_bug_and_reports(tmp_path):
    repo = make_repo(tmp_path / "r")
    agent = RepairAgent(ScriptedLLM([FIX, FIX]), max_iters=2, candidates=1)
    try:
        rep = agent.repair(repo)
        assert rep.success and rep.changed_files == ["calc.py"]
        assert "+    return a + b" in rep.diff
        assert (repo / "calc.py").read_text() == BUGGY  # original untouched until apply()
        agent.apply(rep)
        assert "a + b" in (repo / "calc.py").read_text()
    finally:
        agent.cleanup()


def test_agent_refuses_test_tampering_then_recovers(tmp_path):
    repo = make_repo(tmp_path / "r")
    agent = RepairAgent(ScriptedLLM([CHEAT, FIX]), max_iters=2, candidates=1)
    try:
        rep = agent.repair(repo)
        assert rep.success and rep.iterations == 2
        assert "forbidden" in (rep.candidates[0].error or "")
        assert "test_calc.py" not in rep.changed_files
    finally:
        agent.cleanup()


def test_agent_noop_when_green(tmp_path):
    repo = make_repo(tmp_path / "r")
    (repo / "calc.py").write_text("def add(a, b):\n    return a + b\n")
    llm = ScriptedLLM([])
    agent = RepairAgent(llm)
    rep = agent.repair(repo)
    agent.cleanup()
    assert rep.success and rep.iterations == 0 and llm.usage.calls == 0


def test_metrics():
    assert pass_at_k(5, 0, 1) == 0.0
    assert pass_at_k(5, 5, 3) == 1.0
    assert pass_at_k(4, 2, 1) == pytest.approx(0.5)
    lo, hi = bootstrap_ci([1.0, 0.0, 1.0, 1.0])
    assert 0.0 <= lo <= 0.75 <= hi <= 1.0


def test_benchmark_oracle_and_hidden_tests_catch_overfit(tmp_path):
    cases = tmp_path / "cases"
    make_case(cases / "good")
    make_case(cases / "overfit", gold=HACK)  # passes visible tests, fails hidden ones
    assert [c.name for c in discover(cases)] == ["good", "overfit"]
    rep = run_benchmark(cases, oracle_factory, trials=2, workers=4, max_iters=1, candidates=1)
    s = rep["summary"]
    assert s["total_trials"] == 4 and s["crashed_trials"] == 0
    assert s["resolve_rate_visible"] == 1.0
    assert s["verified_resolve_rate"] == 0.5
    assert s["overfit_rate"] == 0.5
    assert s["fault_file_accuracy"] == 1.0 and s["fault_symbol_accuracy"] == 1.0
    assert s["pass@1"] == 0.5
    good = [t for t in rep["trials"] if t["case"] == "good"][0]
    assert good["verified"] and good["patch_lines"] == 2


def test_cli_bench_oracle_writes_reports(tmp_path):
    cases = tmp_path / "cases"
    make_case(cases / "good")
    out = tmp_path / "reports" / "bench.json"
    code = main(["bench", str(cases), "--oracle", "--out", str(out), "--max-iters", "1", "--candidates", "1"])
    assert code == 0
    data = json.loads(out.read_text())
    assert data["summary"]["verified_resolve_rate"] == 1.0
    assert out.with_suffix(".md").read_text().startswith("# PatchPilot benchmark")
