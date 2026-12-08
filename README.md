# PatchPilot

**Autonomous, test-verified program repair powered by DeepSeek.**

PatchPilot takes a Python repository with a failing test suite and returns a minimal patch that makes it pass. It works out which code is likely at fault from tracebacks, the AST and the test import graph. It then asks an LLM for several candidate patches in parallel as structured search/replace edits, and runs the real test suite on each candidate in its own throwaway copy of the repo. It keeps the best candidate, sends the failed attempts back to the model, and repeats. Nothing reaches your working tree until the tests pass, and only if you pass `--apply`. A benchmark harness ships with it. The harness grades fixes against hidden tests the agent never saw, and reports pass@k with bootstrap confidence intervals, localization accuracy, cost and latency. That way you are measuring real resolve rates rather than patches that overfit the visible tests.

## Results

`deepseek-chat`, 18 seeded-bug cases × 5 trials = 90 repair runs, 2 candidates per iteration, up to 3 iterations, run on 2026-12-09.
Full per-trial record: [reports/bench.md](reports/bench.md) and [reports/bench.json](reports/bench.json).

| Metric | Value |
|---|---|
| **Verified resolve rate** (visible + hidden tests pass), pass@1 | **84.4%** (95% CI 66.7–100%, bootstrap over cases) |
| Visible-only resolve rate | 92.2% |
| Overfit rate (passes visible, fails hidden) | 8.4% |
| pass@3 / pass@5 | 86.7% / 88.9% |
| Fault-file / fault-symbol localization | 88.9% / 96.4% |
| Median patch size | 2 lines |
| Latency p50 / p95 | 4.7 s / 11.2 s |
| Cost | $0.096 for all 90 runs, **$0.0013 per verified fix** (estimate from token prices) |

**Where it fails.** 15 of the 18 cases were fixed in every trial. All misses fall in three of the hardest cases:

| Case | Verified | What went wrong |
|---|---|---|
| `inventory_rollback` | 0/5 | Every trial passed the visible tests with a "check all lines, then deduct" patch, which breaks when one SKU appears on two lines. The hidden tests caught it every time. This is the overfitting the hidden-test harness exists to measure. |
| `percentile_report` | 0/5 | The tests import `report.py`; the bug is in `stats.py`. The agent re-implemented percentile inside `report.py` instead of fixing the shared helper, so direct tests of `stats.percentile` still fail. |
| `money_rounding` | 1/5 | Also cross-file (tests hit `cart.py`, bug in `money.py`). Most trials did not find a fix within 3 iterations. |

The weak spot is cross-file localization when the traceback ends in a different module than the fault. Hidden tests are the only thing that separated a symptom patch from a real fix. The 95% CI is wide because there are only 18 cases; a larger suite (see Roadmap: SWE-bench Lite) is the next step.

---

## How it works

```mermaid
flowchart TD
    A[Copy repo into a temp workspace] --> B[Run baseline tests]
    B -->|already green| Z[Done: nothing to fix]
    B -->|failing| C["Fault localization<br/>traceback frames + AST enclosing symbols<br/>+ modules imported by failing tests"]
    C --> D["Prompt: failing output, ranked source context,<br/>history of failed attempts"]
    D --> E["Best-of-N candidates in parallel<br/>LLM returns JSON search/replace edits<br/>k=0 greedy, k>0 higher temperature"]
    E --> F["Guards: test files read-only, edits all-or-nothing,<br/>path-traversal check, ambiguous match rejected"]
    F -->|rejected| H
    F -->|applied| G[Verify each candidate in its own sandbox clone]
    G --> H{"Strictly better than current best?<br/>(timeout &gt; collection error &gt; failed+errors)"}
    H -->|yes| I[Adopt as new current workspace]
    H -->|no| J[Discard, add to failed-attempt history]
    I --> K{All tests pass?}
    J --> L{Iterations left?}
    K -->|yes| M["Emit unified diff + JSON report<br/>--apply writes changed files back"]
    K -->|no| L
    L -->|yes| C
    L -->|no| N[Stop: best partial result reported]
```

**The loop** (`patchpilot/agent.py`)

1. **Baseline.** The repo is copied to a temp workspace (skipping `.git`, venvs, caches) and the test command runs there. A run that already passes stops immediately.
2. **Fault localization** (`localize.py`). Files are scored by how often they show up in traceback frames, with deeper frames weighted higher. pytest, short-traceback and CPython frame formats are parsed, including Windows drive letters, and site-packages and pytest internals are dropped. Local modules imported by failing test files get a baseline score, so a plain assertion failure with no frame inside the buggy code is still localized. Test files are down-weighted. The top files are packed into a 24k-character context budget. Each file is labelled `SOURCE (editable)` or `TEST (read-only)`, with its traceback lines and the enclosing function or class names taken from the AST.
3. **Best-of-N candidates.** N candidates are generated and verified at the same time in a thread pool. Candidate 0 is greedy (temperature 0.0) and the others explore (0.5, then 1.0). The model must return `{"analysis": ..., "edits": [{"path", "search", "replace"}]}`, which is validated with pydantic.
4. **Patch application** (`patch.py`). Exact matches are tried first. If there is no exact match, PatchPilot falls back to a whitespace-tolerant line match that only accepts a unique hit, and re-indents the replacement to fit.
5. **Verification** (`sandbox.py`). Each candidate gets its own clone of the current workspace and runs the full suite under a timeout. Results are ranked by a *badness* score. A timeout is worse than a collection or syntax error, which is worse than any count of failed tests plus errors. Invalid or unappliable candidates rank below everything.
6. **Selection and feedback.** The best candidate in a round replaces the current workspace only if it is *strictly* better. Rejected edits, non-improving attempts and partial improvements are added to a history. The last 6 entries go into the next prompt as "do not repeat these".

**Anti reward-hacking guards**

- **Test files are read-only.** Any edit to `test_*.py`, `*_test.py`, `conftest.py` or anything under `tests/` rejects the whole candidate.
- **Edits are all-or-nothing.** All edits are staged in memory and written only if every one of them applies. A single failure leaves the files untouched.
- **Path-traversal guard.** An edit that resolves outside the workspace root is refused.
- An empty `search` cannot overwrite an existing file, and a search string that matches more than once is rejected rather than guessed at.
- **Hidden tests** (benchmark mode) are copied in only at grading time, so a patch that special-cases the visible tests counts as an overfit, not a fix.

---

## Quickstart

Requires Python 3.10+.

```bash
cp .env.example .env            # then set DEEPSEEK_API_KEY=... in .env
pip install -e .[dev]
```

> Some shells (zsh, for example) treat the brackets as a glob. If the install fails, quote it: `pip install -e ".[dev]"`.

**Repair a repository**

```bash
patchpilot fix path/to/repo --apply
```

This prints a colored diff and a one-line summary in the form `FIXED <baseline> -> <final> | iters=.. calls=.. cost~$.. time=..s`. With `--apply`, the verified changes are written back into the repo. Without it, your tree is never touched.

Useful flags: `--candidates N` (patches per iteration, default 2), `--max-iters N` (default 3), `--test-cmd "..."` (default `python -m pytest -q --tb=short`), `--timeout S` (default 120), `--model deepseek-reasoner`, `--out report.json`, `--cache-dir ''` (turns the cache off).

Exit codes: `0` fixed, `1` not fixed, `2` configuration or LLM error, `130` interrupted.

**Run the benchmark**

```bash
patchpilot bench bench/cases --trials 5 --workers 8 --out reports/bench.json
```

This writes `reports/bench.json` (the full per-trial record) and `reports/bench.md` (summary, per-category and per-trial tables). `--only case_a case_b` runs a subset.

**Validate the harness offline (no API key, no network)**

```bash
patchpilot bench --oracle
```

Oracle mode replays each case's `gold.json` through the full agent, sandbox and grading pipeline at zero cost. It checks that every case is solvable and that the metrics code works end to end. Every case selected must have a `gold.json`. See [Adding a benchmark case](#adding-a-benchmark-case).

**Docker**

```bash
make docker                      # docker build -t patchpilot:latest .

# Repair runs: network is needed only for outbound HTTPS to DEEPSEEK_BASE_URL.
docker run --rm --env-file .env -v "$PWD:/work" --user "$(id -u):$(id -g)" \
    patchpilot:latest fix path/to/repo --apply

# Offline commands (oracle, tests): no network at all.
docker run --rm --network=none -v "$PWD:/work" patchpilot:latest bench bench/cases --oracle
```

PatchPilot runs the target repo's tests and LLM-written code. The temp-dir sandbox keeps candidates apart from each other and from your working tree, but **it is not a security boundary**. Run untrusted repos in the container, and use `--network=none` whenever no LLM call is needed. For extra hardening add `--read-only --tmpfs /tmp --memory --cpus --pids-limit`. The target repo's own dependencies must be installed in the image (`--build-arg EXTRA_PIP="numpy requests"` or `FROM patchpilot`).

---

## Evaluation methodology

`patchpilot bench` (`patchpilot/evaluate.py`) treats each case × trial as an independent repair run and reports:

| Metric | Definition |
|---|---|
| `resolve_rate_visible` | Share of trials where the visible test suite passes after repair. |
| `verified_resolve_rate` | Share of trials where the visible tests **and** the held-out `hidden/` tests pass. This is the headline number. |
| `overfit_rate` | (resolved − verified) / resolved: patches that satisfy the visible tests but break hidden behaviour. |
| `pass@k` | Unbiased estimator from Chen et al. (2021), `1 − C(n−c, k) / C(n, k)`, averaged over cases. Reported for k ∈ {1, 3, 5}, for each k ≤ `--trials`. |
| `verified_rate_95ci` | Percentile bootstrap 95% CI (2000 resamples, fixed seed). Cases are resampled, not trials, so repeated trials of one case are not treated as independent evidence. |
| `fault_file_accuracy` | Share of patching trials whose changed files include the ground-truth `fault_file` from `case.json`. |
| `fault_symbol_accuracy` | Share of trials where a changed hunk falls inside the ground-truth `fault_symbol` (function or class), found by AST lookup on the original file. |
| `median_patch_lines` | Median added plus removed lines across verified fixes. Smaller is better. |
| `invalid_candidate_rate` | Share of candidates that were malformed JSON, unappliable, or attempted forbidden edits. |
| `latency_p50_s`, `latency_p95_s` | Wall-clock latency per repair (crashed trials excluded). |
| `cost_per_verified_fix_usd` | Total estimated spend divided by verified fixes, so the cost of failed trials is included. |
| `by_category` | Verified rate for each `case.json` category (off-by-one, state leak, etc.). |
| `crashed_trials` | Trials that raised. These are isolated and recorded with the error, never fatal to the run. |

**Isolation of ground truth.** `hidden/`, `gold.json`, `case.json`, `BUG.md` and `README.md` are excluded from the agent's workspace. The agent sees only source and visible tests.

**Reproducibility.** Every LLM response is stored in a content-addressed cache (`.patchpilot/cache` by default). The key is `sha256(model, messages, temperature)` plus a sample index, so best-of-N stays diverse while a rerun replays the exact same responses for free. Tests run with `PYTHONHASHSEED=0`. Cost numbers are *estimates* based on the configured per-token prices.

---

## Scalability

- **Parallel candidates.** The N candidates in an iteration are generated and verified concurrently in a thread pool. The work is I/O- and subprocess-bound, so wall time per iteration stays close to that of a single candidate.
- **Parallel trials.** `--workers` runs case × trial jobs on a worker pool. Each trial gets its own LLM client, so usage and cost accounting stay separate and thread-safe.
- **Crash isolation.** Exceptions inside a trial are caught, logged and recorded as a failed trial with the error, so one broken case cannot take down a long run. Workspaces are always cleaned up in `finally` blocks.
- **Atomic cache writes.** Cache entries go to a temp file and are published with an atomic `replace`, so concurrent workers never read a half-written entry. The per-prompt sample counters are lock-protected.
- **Resilient API client.** Retries on 408/409/429/5xx and transport errors use exponential backoff plus jitter (`min(30, 2^attempt + U(0,1))` seconds, up to `PATCHPILOT_MAX_RETRIES`). Other 4xx errors fail fast with a clear message.

---

## Production hardening

- Test timeouts kill the **whole process tree**: the suite runs in its own process group or session, and is stopped with `killpg` on POSIX and `taskkill /T` on Windows. A hung test cannot keep the output pipes open and stall the agent.
- Candidates never change the current workspace in place. Each one is applied to a fresh clone, so a bad patch cannot affect sibling or later candidates.
- A collection or syntax error ranks worse than any failing run, so a patch that breaks the import is never accepted as an "improvement".
- JSON mode is used for `deepseek-chat`. For `deepseek-reasoner`, sampling parameters and JSON mode are left out (it does not support them), and a tolerant extractor recovers JSON from fenced or prose-wrapped output.
- Prompt size is bounded: test output is tail-truncated to 6k characters, source context is capped at 24k characters, and history keeps the last 6 attempts.
- The API key is excluded from the settings `repr`. `.env` never overrides variables that are already set, and is git-ignored.
- Clear exit codes for scripting and CI. `--apply` writes only files the verified workspace actually changed.
- Docker: multi-stage build, non-root user (uid 10001), no secrets baked in, `--network=none` for offline use.
- CI (`.github/workflows/ci.yml`): ruff plus pytest on Ubuntu and Windows across Python 3.10, 3.11 and 3.12. The live DeepSeek benchmark runs only on manual `workflow_dispatch`, using the repo secret, and uploads `reports/` as an artifact.
- Type checking is configured with mypy (strict-leaning, with the pydantic plugin). Lint uses ruff (`E,F,I,B,UP`).

---

## Configuration

Set these in the environment or in `.env`. Variables already in the environment take precedence.

| Variable | Default | Purpose |
|---|---|---|
| `DEEPSEEK_API_KEY` | *(required)* | DeepSeek API key. Not needed for `--oracle`. |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | OpenAI-compatible endpoint. |
| `PATCHPILOT_MODEL` | `deepseek-chat` | `deepseek-chat` (fast, cheaper) or `deepseek-reasoner` (stronger reasoning). `--model` overrides it. |
| `PATCHPILOT_TIMEOUT_S` | `120` | HTTP timeout per request, in seconds. |
| `PATCHPILOT_MAX_RETRIES` | `4` | Retries on 429/5xx/network errors. |
| `PATCHPILOT_MAX_OUTPUT_TOKENS` | `4096` | Maximum completion tokens per call. |
| `PATCHPILOT_PRICE_IN_PER_M` | `0.27` | USD per 1M input tokens. Used for cost estimates only. |
| `PATCHPILOT_PRICE_OUT_PER_M` | `1.10` | USD per 1M output tokens. Used for cost estimates only. |

---

## Project layout

```
patchpilot/
├── patchpilot/
│   ├── agent.py        # repair loop: localize -> best-of-N -> verify -> select -> feedback
│   ├── localize.py     # traceback parsing, AST symbols, import graph, ranked context
│   ├── patch.py        # search/replace edits, guards, fuzzy match + reindent, diffs
│   ├── sandbox.py      # temp-dir workspaces, test runner, timeouts, process-tree kill
│   ├── llm.py          # DeepSeek client (retries, JSON mode), ScriptedLLM test double
│   ├── cache.py        # content-addressed, atomic, thread-safe LLM response cache
│   ├── evaluate.py     # benchmark harness: hidden tests, pass@k, bootstrap CI, metrics
│   ├── config.py       # Settings from env / .env
│   ├── cli.py          # `patchpilot fix` and `patchpilot bench`
│   └── __main__.py     # python -m patchpilot
├── bench/cases/        # seeded-bug benchmark cases (one project per folder)
├── tests/              # unit tests (patching, sandbox, LLM client, config)
├── .github/workflows/ci.yml
├── Dockerfile
├── Makefile            # install | lint | test | bench | docker
├── pyproject.toml
└── .env.example
```

---

## Adding a benchmark case

Each case is one flat directory. Only the first two items are required:

```
bench/cases/my_case/
├── module.py            # buggy source (what the agent edits)
├── test_module.py       # visible tests; at least one fails on the buggy code
├── hidden/              # optional: held-out test_*.py, copied in only at grading time
│   └── test_module_hidden.py
├── case.json            # optional: metadata + localization ground truth
└── gold.json            # optional: reference fix; enables --oracle
```

`case.json`:

```json
{
  "category": "off-by-one",
  "difficulty": "easy",
  "fault_file": "search.py",
  "fault_symbol": "binary_search",
  "description": "Inclusive loop bound with exclusive hi lets mid reach len(a)."
}
```

`gold.json` uses the same edit format the model must produce:

```json
{
  "analysis": "hi must be an inclusive bound for the lo <= hi loop.",
  "edits": [
    {"path": "search.py", "search": "    lo, hi = 0, len(a)\n", "replace": "    lo, hi = 0, len(a) - 1\n"}
  ]
}
```

Checklist:

- Check the case by hand with `python -m pytest -q -p no:cacheprovider` inside its folder (some tests should fail), then run `patchpilot bench --oracle --only my_case`. The oracle should resolve it and pass the hidden tests.
- Hidden tests should test the *same* behaviour from new angles: other inputs, edge cases, invariants. They should not require new features.
- Without `hidden/`, verified equals resolved for that case. Without `case.json`, it is left out of the localization metrics and listed under category `?`.
- `BUG.md` (a human-readable bug note) is optional and is never shown to the agent.

---

## Roadmap

- **SWE-bench Lite adapter.** Map SWE-bench instances (repo at base commit, FAIL_TO_PASS / PASS_TO_PASS tests) onto the case format and grade with the same harness.
- **Docker-per-trial sandboxing.** Run each candidate's tests in a short-lived container (no network, resource limits) so the sandbox becomes a real security boundary.
- **Multi-language support.** Pluggable test-output parsers and frame regexes, starting with JavaScript/TypeScript (Jest) and Go.
- **Spectrum-based fault localization.** Gather per-test coverage and rank lines by Ochiai suspiciousness, `failed(s) / sqrt(total_failed × (failed(s) + passed(s)))`, combined with the current traceback and import signals.

---

## Resume bullets

Numbers below come from the run in [Results](#results) (`patchpilot bench bench/cases --trials 5`).

- Built **PatchPilot**, an autonomous program-repair agent in Python on the DeepSeek API. It combines traceback-, AST- and import-graph-based fault localization with best-of-N parallel patch generation, and verifies every candidate in an isolated sandbox. It reached a **84.4% verified resolve rate** (pass@1, 95% CI 67–100%) on hidden held-out tests across 18 seeded-bug cases × 5 trials, at **$0.0013 per verified fix**.
- Designed an evaluation harness with hidden-test grading to measure overfitting (**8.4% overfit rate**: patches that passed visible tests but failed hidden ones). It reports unbiased pass@k (Chen et al., 2021), case-level bootstrap confidence intervals, fault-file and fault-symbol localization accuracy (**89% / 96%**), and p50/p95 latency (**4.7 s / 11.2 s**). A content-addressed LLM cache makes reruns reproducible and free.
- Hardened the agent against reward hacking and failure: read-only test files, all-or-nothing edits, a path-traversal guard, process-tree kill on test timeouts, and retries with exponential backoff and jitter. Shipped it with parallel trial execution, crash-isolated trials, a non-root Docker image and CI on Linux and Windows across Python 3.10–3.12.
