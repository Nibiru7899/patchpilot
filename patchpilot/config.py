"""Runtime configuration, loaded from environment variables and an optional .env file."""

from __future__ import annotations

import os
from pathlib import Path

from pydantic import BaseModel, Field


def load_dotenv(path: Path | str = ".env") -> None:
    """Minimal .env loader (KEY=VALUE lines). Never overrides variables already set."""
    p = Path(path)
    if not p.is_file():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


class Settings(BaseModel):
    api_key: str | None = Field(default=None, repr=False)
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-chat"
    request_timeout_s: float = 120.0
    max_retries: int = 4
    max_output_tokens: int = 4096
    # USD per 1M tokens, used only for cost *estimates* in reports. Override via env.
    price_input_per_m: float = 0.27
    price_output_per_m: float = 1.10

    @classmethod
    def from_env(cls, dotenv: Path | str | None = ".env") -> Settings:
        if dotenv is not None:
            load_dotenv(dotenv)
        env = os.environ
        return cls(
            api_key=env.get("DEEPSEEK_API_KEY") or None,
            base_url=env.get("DEEPSEEK_BASE_URL", cls.model_fields["base_url"].default),
            model=env.get("PATCHPILOT_MODEL", cls.model_fields["model"].default),
            request_timeout_s=float(env.get("PATCHPILOT_TIMEOUT_S", 120.0)),
            max_retries=int(env.get("PATCHPILOT_MAX_RETRIES", 4)),
            max_output_tokens=int(env.get("PATCHPILOT_MAX_OUTPUT_TOKENS", 4096)),
            price_input_per_m=float(env.get("PATCHPILOT_PRICE_IN_PER_M", 0.27)),
            price_output_per_m=float(env.get("PATCHPILOT_PRICE_OUT_PER_M", 1.10)),
        )
