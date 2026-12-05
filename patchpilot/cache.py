"""Content-addressed, on-disk LLM response cache: reproducible evals and zero-cost reruns."""

from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any

from .llm import LLMClient, Message, Usage


class CachedLLM:
    """Wraps any LLMClient. Key = sha256(model, messages, temperature, sample index).

    The per-key sample counter keeps best-of-N diverse: N identical prompts map to N cache entries.
    """

    def __init__(self, inner: LLMClient, cache_dir: Path, model: str) -> None:
        self.inner = inner
        self.dir = Path(cache_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.model = model
        self.hits = 0
        self._seen: dict[str, int] = {}
        self._lock = threading.Lock()

    @property
    def usage(self) -> Usage:
        return self.inner.usage

    def _key(self, messages: list[Message], temperature: float) -> str:
        blob = json.dumps({"m": self.model, "msgs": messages, "t": temperature}, sort_keys=True)
        base = hashlib.sha256(blob.encode()).hexdigest()
        with self._lock:
            n = self._seen.get(base, 0)
            self._seen[base] = n + 1
        return f"{base}-{n}"

    def complete_json(self, messages: list[Message], temperature: float = 0.0) -> dict[str, Any]:
        path = self.dir / f"{self._key(messages, temperature)}.json"
        if path.is_file():
            with self._lock:
                self.hits += 1
            return json.loads(path.read_text(encoding="utf-8"))
        out = self.inner.complete_json(messages, temperature)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(out), encoding="utf-8")
        tmp.replace(path)  # atomic publish: safe under concurrent workers
        return out
