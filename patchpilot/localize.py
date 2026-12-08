"""Fault localization: map test-failure output to ranked, budgeted source context for the LLM."""

from __future__ import annotations

import ast
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .patch import is_test_file

# Matches pytest ("path.py:12: in func"), short tb ("path.py:12: AssertionError"),
# and CPython ('File "path.py", line 12') frames. Handles Windows drive letters.
_FRAME_RE = [
    re.compile(r'File "(?P<path>[^"]+\.py)", line (?P<line>\d+)'),
    re.compile(r"(?P<path>(?:[A-Za-z]:)?[^\s:\"'()]+\.py):(?P<line>\d+)"),
]
_SKIP_DIRS = {"site-packages", "dist-packages", ".venv", "venv", "lib/python", "_pytest", "pluggy"}


@dataclass(frozen=True)
class Frame:
    path: str  # relative to workspace root, forward slashes
    line: int


@dataclass
class FileContext:
    path: str
    score: float
    content: str
    hot_lines: list[int]
    is_test: bool


def parse_frames(output: str, root: Path) -> list[Frame]:
    root = root.resolve()
    frames: list[Frame] = []
    for rx in _FRAME_RE:
        for m in rx.finditer(output):
            raw, line = m.group("path"), int(m.group("line"))
            if any(s in raw.replace("\\", "/") for s in _SKIP_DIRS):
                continue
            p = Path(raw)
            p = p if p.is_absolute() else root / p
            try:
                rel = p.resolve().relative_to(root)
            except (ValueError, OSError):
                continue
            if (root / rel).is_file():
                frames.append(Frame(str(rel).replace("\\", "/"), line))
    return frames


def enclosing_symbols(source: str, line: int) -> list[str]:
    """Names of the function/class definitions enclosing `line` (outermost first)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    names: list[str] = []

    defs = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)

    def visit(node: ast.AST) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, defs):
                end = getattr(child, "end_lineno", None) or child.lineno
                if child.lineno <= line <= end:
                    names.append(child.name)
                    visit(child)
                    return
            else:
                visit(child)

    visit(tree)
    return names


def _imported_local_modules(test_source: str, root: Path) -> set[str]:
    """Local .py files a test imports — catches bugs that only surface as assertion mismatches."""
    found: set[str] = set()
    try:
        tree = ast.parse(test_source)
    except SyntaxError:
        return found
    for node in ast.walk(tree):
        mods: list[str] = []
        if isinstance(node, ast.Import):
            mods = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            mods = [node.module]
        for mod in mods:
            rel = mod.replace(".", "/")
            for cand in (f"{rel}.py", f"{rel}/__init__.py", f"src/{rel}.py", f"src/{rel}/__init__.py"):
                if (root / cand).is_file():
                    found.add(cand)
    return found


def localize(root: Path, test_output: str, char_budget: int = 24_000) -> list[FileContext]:
    """Rank workspace files by suspiciousness and return their contents within a char budget.

    Scoring: traceback frames weigh most (deeper frames = closer to the fault), source files beat
    test files, and modules imported by failing tests get a baseline score so pure assertion
    failures (no frame inside the buggy code) are still localized.
    """
    root = Path(root).resolve()
    frames = parse_frames(test_output, root)
    scores: Counter[str] = Counter()
    hot: dict[str, set[int]] = {}
    for depth, fr in enumerate(frames):
        scores[fr.path] += 1.0 + 0.1 * depth
        hot.setdefault(fr.path, set()).add(fr.line)

    for path in list(scores):
        if is_test_file(path):
            for mod in _imported_local_modules(
                (root / path).read_text(encoding="utf-8", errors="replace"), root
            ):
                scores[mod] += 0.75

    if not any(not is_test_file(p) for p in scores):
        # No signal from tracebacks: fall back to every small non-test source file.
        for f in sorted(root.rglob("*.py")):
            rel = str(f.relative_to(root)).replace("\\", "/")
            if not is_test_file(rel) and not any(part.startswith(".") for part in f.parts):
                scores[rel] += 0.1

    ranked = sorted(scores.items(), key=lambda kv: (-(kv[1] * (0.4 if is_test_file(kv[0]) else 1.0)), kv[0]))
    out: list[FileContext] = []
    used = 0
    for path, score in ranked:
        text = (root / path).read_text(encoding="utf-8", errors="replace")
        if used + len(text) > char_budget:
            if out:
                continue
            text = text[:char_budget]
        used += len(text)
        out.append(FileContext(path, round(score, 2), text, sorted(hot.get(path, ())), is_test_file(path)))
    return out


def render_context(files: list[FileContext]) -> str:
    parts = []
    for fc in files:
        role = "TEST (read-only)" if fc.is_test else "SOURCE (editable)"
        hint = ""
        if fc.hot_lines:
            syms = {s for ln in fc.hot_lines for s in enclosing_symbols(fc.content, ln)}
            hint = f" | traceback lines {fc.hot_lines}" + (f" in {sorted(syms)}" if syms else "")
        parts.append(
            f"### {fc.path}  [{role}, suspiciousness={fc.score}{hint}]\n```python\n{fc.content}\n```"
        )
    return "\n\n".join(parts)
