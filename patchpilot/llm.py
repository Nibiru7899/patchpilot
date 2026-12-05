"""LLM clients: a production DeepSeek client (OpenAI-compatible API) and a scripted test double."""

from __future__ import annotations

import json
import logging
import random
import re
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx

from .config import Settings

log = logging.getLogger(__name__)

Message = dict[str, str]


class LLMError(RuntimeError):
    """Raised when the LLM cannot produce a usable response."""


@dataclass
class Usage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    calls: int = 0

    def add(self, prompt: int, completion: int) -> None:
        self.prompt_tokens += prompt
        self.completion_tokens += completion
        self.calls += 1

    def cost_usd(self, settings: Settings) -> float:
        return (
            self.prompt_tokens * settings.price_input_per_m
            + self.completion_tokens * settings.price_output_per_m
        ) / 1_000_000


class LLMClient(Protocol):
    usage: Usage

    def complete_json(self, messages: list[Message], temperature: float = 0.0) -> dict[str, Any]: ...


_FENCE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL)


def extract_json(text: str) -> dict[str, Any]:
    """Parse a JSON object from model output, tolerating code fences and surrounding prose."""
    text = text.strip()
    candidates = [text]
    candidates += _FENCE.findall(text)
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start : end + 1])
    for c in candidates:
        try:
            obj = json.loads(c)
        except json.JSONDecodeError:
            continue
        if isinstance(obj, dict):
            return obj
    raise LLMError(f"Model output is not a JSON object: {text[:200]!r}")


class DeepSeekClient:
    """Thin, retrying client for DeepSeek's OpenAI-compatible chat completions endpoint."""

    RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504}

    def __init__(self, settings: Settings, transport: httpx.BaseTransport | None = None) -> None:
        if not settings.api_key:
            raise LLMError("DEEPSEEK_API_KEY is not set (env var or .env file).")
        self.settings = settings
        self.usage = Usage()
        self._http = httpx.Client(
            base_url=settings.base_url.rstrip("/"),
            timeout=settings.request_timeout_s,
            headers={"Authorization": f"Bearer {settings.api_key}"},
            transport=transport,
        )

    @property
    def _is_reasoner(self) -> bool:
        return "reasoner" in self.settings.model

    def _payload(self, messages: list[Message], temperature: float) -> dict[str, Any]:
        body: dict[str, Any] = {
            "model": self.settings.model,
            "messages": messages,
            "max_tokens": self.settings.max_output_tokens,
        }
        # deepseek-reasoner ignores sampling params and does not support JSON mode.
        if not self._is_reasoner:
            body["temperature"] = temperature
            body["response_format"] = {"type": "json_object"}
        return body

    def complete_json(self, messages: list[Message], temperature: float = 0.0) -> dict[str, Any]:
        payload = self._payload(messages, temperature)
        last_err: Exception | None = None
        for attempt in range(self.settings.max_retries + 1):
            try:
                resp = self._http.post("/chat/completions", json=payload)
                if resp.status_code in self.RETRY_STATUS:
                    raise httpx.HTTPStatusError(
                        f"retryable status {resp.status_code}", request=resp.request, response=resp
                    )
                resp.raise_for_status()
                data = resp.json()
                usage = data.get("usage") or {}
                self.usage.add(usage.get("prompt_tokens", 0), usage.get("completion_tokens", 0))
                content = data["choices"][0]["message"].get("content") or ""
                return extract_json(content)
            except (httpx.TransportError, httpx.HTTPStatusError) as e:
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status is not None and status not in self.RETRY_STATUS:
                    raise LLMError(f"DeepSeek API error {status}: {e.response.text[:300]}") from e
                last_err = e
                if attempt == self.settings.max_retries:
                    break
                delay = min(30.0, (2**attempt) + random.uniform(0, 1))
                log.warning("LLM call failed (%s); retry %d in %.1fs", e, attempt + 1, delay)
                time.sleep(delay)
        raise LLMError(f"DeepSeek API failed after retries: {last_err}")

    def close(self) -> None:
        self._http.close()


@dataclass
class ScriptedLLM:
    """Deterministic LLM double that replays canned responses. Used by tests and offline demos."""

    responses: list[dict[str, Any]]
    usage: Usage = field(default_factory=Usage)
    prompts: list[list[Message]] = field(default_factory=list)

    def complete_json(self, messages: list[Message], temperature: float = 0.0) -> dict[str, Any]:
        self.prompts.append(messages)
        self.usage.add(sum(len(m["content"]) // 4 for m in messages), 50)
        if not self.responses:
            raise LLMError("ScriptedLLM exhausted")
        return self.responses.pop(0)
