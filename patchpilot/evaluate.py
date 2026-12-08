"""Benchmark harness: parallel trials, hidden-test verification, pass@k, bootstrap CIs, localization accuracy.

Case layout (flat; only the first two are required)::

    <case>/            source + visible tests (what the agent sees)
    <case>/hidden/     held-out tests, copied in only at grading time (detects overfit patches)
    <case>/case.json   {"category", "difficulty", "fault_file", "fault_symbol", "description"}
    <case>/gold.json   ground-truth fix in PatchPilot edit format (powers the offline oracle)
"""

from __future__ import annotations

import difflib
import json
import logging
import math
import random
import shutil
import statistics
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .agent import RepairAgent
from .llm import LLMClient, ScriptedLLM
from .localize import enclosing_symbols
from .sandbox import DEFAULT_TEST_CMD

log = logging.getLogger(__name__)

GRADING_ONLY = ("hidden", "gold.json", "case.json", "BUG.md", "README.md")

LLMFactory = Callable[["Case"], LLMClient]


@dataclass
class Case:
    name: str
    path: Path
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def gold(self) -> dict[str, Any] | None:
        p = self.path / "gold.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None

    @property
    def hidden_dir(self) -> Path | None:
        d = self.path / "hidden"
        return d if d.is_dir() and any(d.glob("test_*.py")) else None


@dataclass
class TrialResult:
    case: str
    trial: int
    category: str
    difficulty: str
    resolved: bool  # visible tests pass
    verified: bool  # visible AND hidden tests pass
    hidden: str | None
    fault_file_hit: bool | None
    fault_symbol_hit: bool | None
    patch_lines: int
    iterations: int
    llm_calls: int
    tokens: int
    cost_usd: float
    duration_s: float
    invalid_candidates: int
    total_candidates: int
    error: str | None = None
    diff: str = ""


def discover(cases_dir: Path) -> list[Case]:
    cases = []
    for d in sorted(Path(cases_dir).iterdir()):
        if d.is_dir() and any(d.glob("test_*.py")):
            meta_p = d / "case.json"
            meta = json.loads(meta_p.read_text(encoding="utf-8")) if meta_p.is_file() else {}
            cases.append(Case(d.name, d, meta))
    return cases


def oracle_factory(case: Case) -> LLMClient:
    """Replays the gold patch: validates the whole harness end-to-end with zero API calls."""
    gold = case.gold
    if gold is None:
        raise FileNotFoundError(f"{case.name}: no gold.json for oracle mode")
    return ScriptedLLM([gold] * 64)


# -- metrics ------------------------------------------------------------------------------------
def pass_at_k(n: int, c: int, k: int) -> float:
    """Unbiased pass@k estimator (Chen et al., 2021)."""
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


def bootstrap_ci(
    values: list[float], iters: int = 2000, alpha: float = 0.05, seed: int = 0
) -> tuple[float, float]:
    if not values:
        return (0.0, 0.0)
    rng = random.Random(seed)
    means = sorted(statistics.fmean(rng.choices(values, k=len(values))) for _ in range(iters))
    return means[int(iters * alpha / 2)], means[int(iters * (1 - alpha / 2)) - 1]


def _percentile(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]


def _patch_lines(diff: str) -> int:
    return sum(1 for ln in diff.splitlines() if ln[:1] in "+-" and not ln.startswith(("+++", "---")))


def _symbol_hit(original: Path, patched: Path, fault_file: str, symbol: str) -> bool:
    a, b = original / fault_file, patched / fault_file
    if not (a.is_file() and b.is_file()):
        return False
    old, new = a.read_text(encoding="utf-8").splitlines(), b.read_text(encoding="utf-8").splitlines()
    leaf = symbol.split(".")[-1]
    src = "\n".join(old)
    for tag, i1, i2, _j1, _j2 in difflib.SequenceMatcher(a=old, b=new).get_opcodes():
        if tag == "equal":
            continue
        for ln in range(i1 + 1, max(i1 + 1, i2) + 1):
            if leaf in enclosing_symbols(src, ln):
                return True
    return False


# -- running ------------------------------------------------------------------------------------
def run_trial(
    case: Case,
    trial: int,
    llm_factory: LLMFactory,
    *,
    test_cmd: str = DEFAULT_TEST_CMD,
    max_iters: int = 3,
    candidates: int = 2,
    test_timeout_s: float = 60.0,
    cost_per_token: tuple[float, float] = (0.0, 0.0),
) -> TrialResult:
    meta = case.meta
    base = dict(
        case=case.name,
        trial=trial,
        category=meta.get("category", "?"),
        difficulty=meta.get("difficulty", "?"),
    )
    try:
        llm = llm_factory(case)
    except Exception as e:  # crash isolation covers client construction too
        return TrialResult(
            **base,
            resolved=False,
            verified=False,
            hidden=None,
            fault_file_hit=None,
            fault_symbol_hit=None,
            patch_lines=0,
            iterations=0,
            llm_calls=0,
            tokens=0,
            cost_usd=0.0,
            duration_s=0.0,
            invalid_candidates=0,
            total_candidates=0,
            error=f"{type(e).__name__}: {e}",
        )
    agent = RepairAgent(
        llm,
        test_cmd=test_cmd,
        max_iters=max_iters,
        candidates=candidates,
        test_timeout_s=test_timeout_s,
        cost_fn=lambda: (
            llm.usage.prompt_tokens * cost_per_token[0] + llm.usage.completion_tokens * cost_per_token[1]
        ),
        on_event=lambda m: log.debug("[%s#%d] %s", case.name, trial, m),
    )
    try:
        rep = agent.repair(case.path, exclude=GRADING_ONLY)
        ws = agent._last_workspace
        hidden_summary, verified = None, rep.success
        if rep.success and case.hidden_dir is not None and ws is not None:
            grader = ws.clone()
            try:
                for t in case.hidden_dir.glob("test_*.py"):
                    shutil.copy2(t, grader.path / t.name)
                hres = grader.run_tests(test_cmd, test_timeout_s)
                hidden_summary, verified = hres.summary(), hres.ok
            finally:
                grader.cleanup()
        ff, fs = meta.get("fault_file"), meta.get("fault_symbol")
        file_hit = (ff in rep.changed_files) if (ff and rep.changed_files) else (None if not ff else False)
        sym_hit = None
        if ff and fs and ws is not None and rep.changed_files:
            sym_hit = _symbol_hit(case.path, ws.path, ff, fs)
        return TrialResult(
            **base,
            resolved=rep.success,
            verified=verified,
            hidden=hidden_summary,
            fault_file_hit=file_hit,
            fault_symbol_hit=sym_hit,
            patch_lines=_patch_lines(rep.diff),
            iterations=rep.iterations,
            llm_calls=rep.llm_calls,
            tokens=rep.prompt_tokens + rep.completion_tokens,
            cost_usd=rep.cost_usd,
            duration_s=rep.duration_s,
            invalid_candidates=sum(1 for c in rep.candidates if c.error),
            total_candidates=len(rep.candidates),
            diff=rep.diff,
        )
    except Exception as e:  # one broken case must never kill a 500-case run
        log.exception("trial %s#%d crashed", case.name, trial)
        return TrialResult(
            **base,
            resolved=False,
            verified=False,
            hidden=None,
            fault_file_hit=None,
            fault_symbol_hit=None,
            patch_lines=0,
            iterations=0,
            llm_calls=0,
            tokens=0,
            cost_usd=0.0,
            duration_s=0.0,
            invalid_candidates=0,
            total_candidates=0,
            error=f"{type(e).__name__}: {e}",
        )
    finally:
        agent.cleanup()


def run_benchmark(
    cases_dir: Path,
    llm_factory: LLMFactory,
    *,
    trials: int = 1,
    workers: int = 4,
    ks: tuple[int, ...] = (1, 3, 5),
    only: list[str] | None = None,
    on_result: Callable[[TrialResult], None] | None = None,
    **trial_kwargs: Any,
) -> dict[str, Any]:
    cases = [c for c in discover(cases_dir) if not only or c.name in only]
    if not cases:
        raise FileNotFoundError(f"no benchmark cases found in {cases_dir}")
    jobs = [(c, t) for c in cases for t in range(trials)]
    results: list[TrialResult] = []
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futs = {pool.submit(run_trial, c, t, llm_factory, **trial_kwargs): (c, t) for c, t in jobs}
        for f in as_completed(futs):
            r = f.result()
            results.append(r)
            if on_result:
                on_result(r)
    results.sort(key=lambda r: (r.case, r.trial))
    return summarize(results, trials, ks)


def summarize(results: list[TrialResult], trials: int, ks: tuple[int, ...] = (1, 3, 5)) -> dict[str, Any]:
    by_case: dict[str, list[TrialResult]] = {}
    for r in results:
        by_case.setdefault(r.case, []).append(r)
    per_case_verified = [statistics.fmean(1.0 if r.verified else 0.0 for r in rs) for rs in by_case.values()]
    pak = {
        f"pass@{k}": round(
            statistics.fmean(pass_at_k(len(rs), sum(r.verified for r in rs), k) for rs in by_case.values()), 4
        )
        for k in ks
        if k <= trials
    }
    lo, hi = bootstrap_ci(per_case_verified)
    n = len(results)
    resolved = [r for r in results if r.resolved]
    verified = [r for r in results if r.verified]
    total_cost = sum(r.cost_usd for r in results)
    durations = [r.duration_s for r in results if not r.error]
    file_hits = [r.fault_file_hit for r in results if r.fault_file_hit is not None]
    sym_hits = [r.fault_symbol_hit for r in results if r.fault_symbol_hit is not None]
    cats: dict[str, list[TrialResult]] = {}
    for r in results:
        cats.setdefault(r.category, []).append(r)
    cand_total = sum(r.total_candidates for r in results)
    return {
        "summary": {
            "cases": len(by_case),
            "trials_per_case": trials,
            "total_trials": n,
            "resolve_rate_visible": round(len(resolved) / n, 4) if n else 0.0,
            "verified_resolve_rate": round(len(verified) / n, 4) if n else 0.0,
            "verified_rate_95ci": [round(lo, 4), round(hi, 4)],
            "overfit_rate": round((len(resolved) - len(verified)) / len(resolved), 4) if resolved else 0.0,
            **pak,
            "fault_file_accuracy": round(statistics.fmean(file_hits), 4) if file_hits else None,
            "fault_symbol_accuracy": round(statistics.fmean(sym_hits), 4) if sym_hits else None,
            "median_patch_lines": statistics.median([r.patch_lines for r in verified]) if verified else None,
            "invalid_candidate_rate": round(sum(r.invalid_candidates for r in results) / cand_total, 4)
            if cand_total
            else 0.0,
            "mean_iterations": round(statistics.fmean([r.iterations for r in results]), 2)
            if results
            else 0.0,
            "latency_p50_s": round(_percentile(durations, 0.5), 2),
            "latency_p95_s": round(_percentile(durations, 0.95), 2),
            "total_tokens": sum(r.tokens for r in results),
            "total_cost_usd": round(total_cost, 4),
            "cost_per_verified_fix_usd": round(total_cost / len(verified), 4) if verified else None,
            "crashed_trials": sum(1 for r in results if r.error),
        },
        "by_category": {
            k: {
                "trials": len(v),
                "verified_rate": round(statistics.fmean(1.0 if r.verified else 0.0 for r in v), 4),
            }
            for k, v in sorted(cats.items())
        },
        "trials": [asdict(r) for r in results],
    }


def to_markdown(report: dict[str, Any], title: str = "PatchPilot benchmark") -> str:
    s = report["summary"]
    lines = [f"# {title}", "", "| metric | value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in s.items()]
    lines += ["", "## By category", "", "| category | trials | verified rate |", "|---|---|---|"]
    lines += [f"| {k} | {v['trials']} | {v['verified_rate']:.0%} |" for k, v in report["by_category"].items()]
    lines += [
        "",
        "## Trials",
        "",
        "| case | trial | visible | hidden | file hit | symbol hit | patch lines | iters | cost $ | time s |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for t in report["trials"]:
        lines.append(
            f"| {t['case']} | {t['trial']} | {'PASS' if t['resolved'] else 'FAIL'} | {t['hidden'] or '-'} | "
            f"{t['fault_file_hit']} | {t['fault_symbol_hit']} | {t['patch_lines']} | {t['iterations']} | "
            f"{t['cost_usd']:.4f} | {t['duration_s']} |" + (f" error: {t['error']}" if t["error"] else "")
        )
    return "\n".join(lines) + "\n"
