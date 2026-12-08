"""Command-line interface: `patchpilot fix` and `patchpilot bench`."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.logging import RichHandler
from rich.syntax import Syntax
from rich.table import Table

from . import __version__
from .agent import RepairAgent
from .cache import CachedLLM
from .config import Settings
from .evaluate import oracle_factory, run_benchmark, to_markdown
from .llm import DeepSeekClient, LLMClient, LLMError
from .sandbox import DEFAULT_TEST_CMD

console = Console(stderr=True)


def _make_llm(settings: Settings, cache_dir: str | None) -> LLMClient:
    llm: LLMClient = DeepSeekClient(settings)
    return CachedLLM(llm, Path(cache_dir), settings.model) if cache_dir else llm


def _cost_fn(llm: LLMClient, s: Settings):
    return lambda: llm.usage.cost_usd(s)


def cmd_fix(args: argparse.Namespace) -> int:
    settings = Settings.from_env()
    if args.model:
        settings.model = args.model
    llm = _make_llm(settings, args.cache_dir)
    agent = RepairAgent(
        llm,
        test_cmd=args.test_cmd,
        max_iters=args.max_iters,
        candidates=args.candidates,
        test_timeout_s=args.timeout,
        cost_fn=_cost_fn(llm, settings),
        on_event=lambda m: console.log(m),
    )
    try:
        report = agent.repair(Path(args.repo))
        if report.diff:
            console.print(Syntax(report.diff, "diff", theme="ansi_dark"))
        status = "[green]FIXED[/]" if report.success else "[red]NOT FIXED[/]"
        console.print(
            f"{status}  {report.baseline} -> {report.final} | iters={report.iterations} "
            f"calls={report.llm_calls} cost~${report.cost_usd:.4f} time={report.duration_s}s"
        )
        if args.out:
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(report.to_dict(), indent=2), encoding="utf-8")
        if args.apply and report.success and report.changed_files:
            agent.apply(report)
            console.print(f"applied to: {', '.join(report.changed_files)}")
        return 0 if report.success else 1
    finally:
        agent.cleanup()


def cmd_bench(args: argparse.Namespace) -> int:
    settings = Settings.from_env()
    if args.model:
        settings.model = args.model
    if args.oracle:
        factory = oracle_factory
        price = (0.0, 0.0)
    else:
        if not settings.api_key:
            raise LLMError("DEEPSEEK_API_KEY is not set; use --oracle for an offline harness check.")
        cache_dir = args.cache_dir

        def factory(case):  # one client per trial: isolated usage accounting, thread-safe
            return _make_llm(settings, cache_dir)

        price = (settings.price_input_per_m / 1e6, settings.price_output_per_m / 1e6)

    def progress(r):
        mark = "[green]✓[/]" if r.verified else ("[yellow]~[/]" if r.resolved else "[red]✗[/]")
        console.log(
            f"{mark} {r.case}#{r.trial} hidden={r.hidden} {r.duration_s}s"
            + (f" {r.error}" if r.error else "")
        )

    report = run_benchmark(
        Path(args.cases),
        factory,
        trials=args.trials,
        workers=args.workers,
        only=args.only or None,
        on_result=progress,
        test_cmd=args.test_cmd,
        max_iters=args.max_iters,
        candidates=args.candidates,
        test_timeout_s=args.timeout,
        cost_per_token=price,
    )
    report["config"] = {
        "model": "oracle" if args.oracle else settings.model,
        "trials": args.trials,
        "candidates": args.candidates,
        "max_iters": args.max_iters,
        "version": __version__,
    }
    table = Table(title="PatchPilot benchmark")
    table.add_column("metric")
    table.add_column("value", justify="right")
    for k, v in report["summary"].items():
        table.add_row(k, str(v))
    console.print(table)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2), encoding="utf-8")
        out.with_suffix(".md").write_text(to_markdown(report), encoding="utf-8")
        console.print(f"wrote {out} and {out.with_suffix('.md')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="patchpilot", description="Autonomous, test-verified program repair.")
    p.add_argument("--version", action="version", version=f"patchpilot {__version__}")
    p.add_argument("-v", "--verbose", action="store_true")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--test-cmd", default=DEFAULT_TEST_CMD, help="command that runs the test suite")
        sp.add_argument("--max-iters", type=int, default=3)
        sp.add_argument("--candidates", type=int, default=2, help="patches sampled + verified per iteration")
        sp.add_argument("--timeout", type=float, default=120.0, help="test-suite timeout (s)")
        sp.add_argument("--model", help="override PATCHPILOT_MODEL (deepseek-chat | deepseek-reasoner)")
        sp.add_argument("--cache-dir", default=".patchpilot/cache", help="LLM response cache ('' to disable)")
        sp.add_argument("--out", help="write JSON report here")

    f = sub.add_parser("fix", help="repair a repository so its tests pass")
    f.add_argument("repo")
    f.add_argument("--apply", action="store_true", help="write the verified fix back to the repo")
    common(f)
    f.set_defaults(func=cmd_fix)

    b = sub.add_parser("bench", help="evaluate on a benchmark suite")
    b.add_argument("cases", nargs="?", default="bench/cases")
    b.add_argument("--trials", type=int, default=1, help="independent runs per case (enables pass@k)")
    b.add_argument("--workers", type=int, default=4, help="parallel trials")
    b.add_argument("--only", nargs="*", help="run only these case names")
    b.add_argument("--oracle", action="store_true", help="replay gold patches (offline harness validation)")
    common(b)
    b.set_defaults(func=cmd_bench)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if getattr(args, "cache_dir", None) == "":
        args.cache_dir = None
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(message)s",
        handlers=[RichHandler(console=console, show_path=False)],
    )
    try:
        return args.func(args)
    except LLMError as e:
        console.print(f"[red]error:[/] {e}")
        return 2
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
