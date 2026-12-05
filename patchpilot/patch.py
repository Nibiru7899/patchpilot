"""Search/replace edit application with safety guards and whitespace-tolerant matching."""

from __future__ import annotations

import difflib
import re
from pathlib import Path

from pydantic import BaseModel, field_validator


class PatchError(ValueError):
    """An edit could not be applied safely."""


class Edit(BaseModel):
    path: str
    search: str
    replace: str

    @field_validator("path")
    @classmethod
    def _clean(cls, v: str) -> str:
        v = v.strip().replace("\\", "/")
        while v.startswith("./"):
            v = v[2:]
        return v


def is_test_file(rel: str) -> bool:
    name = Path(rel).name
    parts = Path(rel).parts
    return name.startswith("test_") or name.endswith("_test.py") or name == "conftest.py" or "tests" in parts


def _resolve(root: Path, rel: str) -> Path:
    target = (root / rel).resolve()
    if root.resolve() not in target.parents:
        raise PatchError(f"Refusing to edit outside workspace: {rel}")
    return target


def _fuzzy_find(content: str, search: str) -> tuple[int, int] | None:
    """Locate `search` ignoring differences in indentation/trailing whitespace, line by line."""
    s_lines = [l.strip() for l in search.strip("\n").splitlines()]
    if not s_lines:
        return None
    c_lines = content.splitlines(keepends=True)
    stripped = [l.strip() for l in c_lines]
    hits = [
        i for i in range(len(c_lines) - len(s_lines) + 1) if stripped[i : i + len(s_lines)] == s_lines
    ]
    if len(hits) != 1:
        return None
    i = hits[0]
    start = sum(len(l) for l in c_lines[:i])
    end = start + sum(len(l) for l in c_lines[i : i + len(s_lines)])
    return start, end


def _reindent(original_block: str, search: str, replace: str) -> str:
    """Shift `replace` so its indentation matches the block it replaces in the file."""
    def indent(s: str) -> int:
        for line in s.splitlines():
            if line.strip():
                return len(line) - len(line.lstrip())
        return 0

    delta = indent(original_block) - indent(search)
    if delta == 0:
        return replace
    out = []
    for line in replace.splitlines(keepends=True):
        if not line.strip():
            out.append(line)
        elif delta > 0:
            out.append(" " * delta + line)
        else:
            out.append(re.sub(rf"^ {{0,{-delta}}}", "", line))
    return "".join(out)


def apply_edits(root: Path, edits: list[Edit], allow_test_edits: bool = False) -> list[str]:
    """Apply edits in place. All-or-nothing: on any failure, no file is modified."""
    root = Path(root)
    staged: dict[Path, str] = {}
    for e in edits:
        if not allow_test_edits and is_test_file(e.path):
            raise PatchError(f"Edits to test files are forbidden (anti reward-hacking): {e.path}")
        target = _resolve(root, e.path)
        if e.search == "":
            if target.exists() and target not in staged:
                raise PatchError(f"Empty search on existing file {e.path}; refusing to overwrite")
            staged[target] = staged.get(target, "") + e.replace
            continue
        if target not in staged:
            if not target.is_file():
                raise PatchError(f"File not found: {e.path}")
            staged[target] = target.read_text(encoding="utf-8")
        content = staged[target]
        count = content.count(e.search)
        if count == 1:
            staged[target] = content.replace(e.search, e.replace, 1)
        elif count > 1:
            raise PatchError(f"Search text is ambiguous ({count} matches) in {e.path}")
        else:
            span = _fuzzy_find(content, e.search)
            if span is None:
                raise PatchError(f"Search text not found in {e.path}")
            s, t = span
            block = content[s:t]
            repl = _reindent(block, e.search, e.replace)
            if block.endswith("\n") and not repl.endswith("\n"):
                repl += "\n"
            staged[target] = content[:s] + repl + content[t:]
    for target, text in staged.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
    return sorted({str(t.relative_to(root.resolve())).replace("\\", "/") for t in staged})


def unified_diff(original_root: Path, new_root: Path, files: list[str]) -> str:
    chunks = []
    for rel in sorted(files):
        a, b = Path(original_root) / rel, Path(new_root) / rel
        old = a.read_text(encoding="utf-8").splitlines(keepends=True) if a.exists() else []
        new = b.read_text(encoding="utf-8").splitlines(keepends=True) if b.exists() else []
        chunks.extend(difflib.unified_diff(old, new, f"a/{rel}", f"b/{rel}"))
    return "".join(chunks)
