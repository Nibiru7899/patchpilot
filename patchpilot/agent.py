"""The repair loop: localize -> propose N candidate patches -> verify each in a sandbox -> keep the best."""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .llm import LLMClient, LLMError
from .localize import localize, render_context
from .patch import Edit, PatchError, apply_edits, unified_diff
from .sandbox import DEFAULT_TEST_CMD, TestResult, Workspace

log = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are PatchPilot, an expert software engineer that fixes bugs so a failing test suite passes.
Rules:
- Fix the root cause in SOURCE files. Test files are read-only and the tests define correct behaviour.
- Make the smallest correct change. Do not add debugging prints or change public APIs.
- Respond with ONLY a JSON object of this shape:
{"analysis": "<one or two sentences on the root cause>",
 "edits": [{"path": "<relative path>", "search": "<exact existing text, a few full lines>", "replace": "<new text>"}]}
- `search` must be copied verbatim from the file and be unique within it; include whole lines."""  # noqa: E501


@dataclass
class Candidate:
    iteration: int
    index: int
    analysis: str
    edits: list[dict[str, str]]
    result: str
    badness: int
    error: str | None = None


@dataclass
class RepairReport:
    repo: str
    success: bool
    baseline: str
    final: str
    iterations: int
    diff: str
    changed_files: list[str]
    candidates: list[Candidate] = field(default_factory=list)
    llm_calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    duration_s: float = 0.0
    stop_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _tail(text: str, n: int = 6000) -> str:
    return text if len(text) <= n else "...[truncated]...\n" + text[-n:]


class RepairAgent:
    def __init__(
        self,
        llm: LLMClient,
        test_cmd: str = DEFAULT_TEST_CMD,
        max_iters: int = 4,
        candidates: int = 2,
        test_timeout_s: float = 120.0,
        cost_fn: Callable[[], float] | None = None,
        on_event: Callable[[str], None] | None = None,
    ) -> None:
        if max_iters < 1 or candidates < 1:
            raise ValueError("max_iters and candidates must be >= 1")
        self.llm = llm
        self.test_cmd = test_cmd
        self.max_iters = max_iters
        self.n_candidates = candidates
        self.test_timeout_s = test_timeout_s
        self.cost_fn = cost_fn or (lambda: 0.0)
        self.emit = on_event or (lambda msg: log.info(msg))

    # -- prompting -------------------------------------------------------------------------
    def _messages(self, ws: Workspace, result: TestResult, history: list[str]) -> list[dict[str, str]]:
        ctx = render_context(localize(ws.path, result.output))
        user = [
            f"Test command: {self.test_cmd}",
            f"Current status: {result.summary()}",
            f"## Failing test output\n```\n{_tail(result.output)}\n```",
            f"## Relevant files (ranked by suspiciousness)\n{ctx}",
        ]
        if history:
            user.append(
                "## Previous attempts that did NOT fully work (do not repeat them)\n"
                + "\n".join(history[-6:])
            )
        return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": "\n\n".join(user)}]

    # -- one candidate ---------------------------------------------------------------------
    def _try_candidate(
        self, base: Workspace, messages: list[dict[str, str]], it: int, k: int
    ) -> tuple[Candidate, Workspace | None, TestResult | None]:
        temperature = min(1.0, 0.0 + 0.5 * k)  # k=0 greedy, others explore
        try:
            raw = self.llm.complete_json(messages, temperature=temperature)
            edits = [Edit.model_validate(e) for e in raw.get("edits", [])]
            if not edits:
                raise PatchError("model returned no edits")
        except (LLMError, ValidationError, PatchError, TypeError, AttributeError) as e:
            return Candidate(it, k, "", [], "invalid", 10**7, error=str(e)[:300]), None, None
        analysis = str(raw.get("analysis", ""))[:500]
        trial = base.clone()
        try:
            apply_edits(trial.path, edits)
        except PatchError as e:
            trial.cleanup()
            return (
                Candidate(it, k, analysis, [e.model_dump() for e in edits], "patch-failed", 10**7, str(e)),
                None,
                None,
            )
        res = trial.run_tests(self.test_cmd, self.test_timeout_s)
        cand = Candidate(it, k, analysis, [e.model_dump() for e in edits], res.summary(), res.badness)
        return cand, trial, res

    # -- main loop -------------------------------------------------------------------------
    def repair(self, repo: Path, exclude: tuple[str, ...] = ()) -> RepairReport:
        start = time.perf_counter()
        repo = Path(repo).resolve()
        current = Workspace(repo, exclude=exclude)
        try:
            baseline = current.run_tests(self.test_cmd, self.test_timeout_s)
            self.emit(f"baseline: {baseline.summary()}")
            best_res = baseline
            history: list[str] = []
            all_cands: list[Candidate] = []
            stop = "max iterations reached"
            it = 0
            if baseline.ok:
                stop = "tests already pass"
            for it in range(1, self.max_iters + 1):
                if best_res.ok:
                    break
                messages = self._messages(current, best_res, history)
                round_best: tuple[Candidate, Workspace, TestResult] | None = None
                # Candidates are independent: generate + verify them concurrently (I/O + subprocess bound).
                with ThreadPoolExecutor(max_workers=self.n_candidates) as pool:
                    futures = [
                        pool.submit(self._try_candidate, current, messages, it, k)
                        for k in range(self.n_candidates)
                    ]
                    outcomes = [f.result() for f in futures]
                for cand, trial, res in outcomes:
                    all_cands.append(cand)
                    self.emit(
                        f"iter {it} cand {cand.index}: {cand.result}"
                        + (f" ({cand.error})" if cand.error else "")
                    )
                    if trial is None or res is None:
                        history.append(f"- iter {it}: edits rejected: {cand.error}")
                        continue
                    if round_best is None or res.badness < round_best[2].badness:
                        if round_best is not None:
                            round_best[1].cleanup()
                        round_best = (cand, trial, res)
                    else:
                        trial.cleanup()
                if round_best and round_best[2].badness < best_res.badness:
                    cand, trial, res = round_best
                    current.cleanup()
                    current, best_res = trial, res
                    self.emit(f"iter {it}: accepted candidate {cand.index} -> {res.summary()}")
                    if not res.ok:
                        history.append(f"- iter {it}: applied {cand.edits} -> improved to {res.summary()}")
                else:
                    if round_best:
                        cand = round_best[0]
                        history.append(f"- iter {it}: tried {cand.edits} -> {cand.result} (no improvement)")
                        round_best[1].cleanup()
            if best_res.ok and not baseline.ok:
                stop = "all tests pass"

            changed = _changed_files(repo, current.path)
            usage = self.llm.usage
            return RepairReport(
                repo=str(repo),
                success=best_res.ok,
                baseline=baseline.summary(),
                final=best_res.summary(),
                iterations=it if not baseline.ok else 0,
                diff=unified_diff(repo, current.path, changed),
                changed_files=changed,
                candidates=all_cands,
                llm_calls=usage.calls,
                prompt_tokens=usage.prompt_tokens,
                completion_tokens=usage.completion_tokens,
                cost_usd=round(self.cost_fn(), 6),
                duration_s=round(time.perf_counter() - start, 2),
                stop_reason=stop,
            )
        finally:
            self._last_workspace = current  # kept so callers may `apply()`; freed by `cleanup()`

    def apply(self, report: RepairReport) -> None:
        """Write the verified fix back to the original repository."""
        ws = getattr(self, "_last_workspace", None)
        if ws is None:
            raise RuntimeError("no repair has been run")
        for rel in report.changed_files:
            src = ws.path / rel
            dst = Path(report.repo) / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

    def cleanup(self) -> None:
        ws = getattr(self, "_last_workspace", None)
        if ws is not None:
            ws.cleanup()
            self._last_workspace = None


def _changed_files(original: Path, new: Path) -> list[str]:
    changed = []
    for f in new.rglob("*.py"):
        rel = f.relative_to(new)
        o = original / rel
        if "__pycache__" in rel.parts:
            continue
        if not o.exists() or o.read_bytes() != f.read_bytes():
            changed.append(str(rel).replace("\\", "/"))
    return sorted(changed)
