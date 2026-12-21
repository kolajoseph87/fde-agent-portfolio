"""Settings, read once from environment variables. No secrets in code."""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from .auth import parse_key_hashes


def _int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def _float(name: str, default: float) -> float:
    try:
        value = float(os.environ.get(name, default))
    except ValueError:
        return default
    return value if value >= 0 else default


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.environ.get("APP_ENV", "prod"))
    llm_provider: str = field(default_factory=lambda: os.environ.get("LLM_PROVIDER", "mock"))
    api_key_hashes: dict[str, str] = field(default_factory=lambda: parse_key_hashes(os.environ.get("API_KEY_HASHES", "")))
    max_input_chars: int = field(default_factory=lambda: _int("MAX_INPUT_CHARS", 2000))
    max_body_bytes: int = field(default_factory=lambda: _int("MAX_BODY_BYTES", 8192))
    max_steps: int = field(default_factory=lambda: _int("MAX_AGENT_STEPS", 5))
    max_seconds: int = field(default_factory=lambda: _int("MAX_AGENT_SECONDS", 60))
    rate_limit_per_min: int = field(default_factory=lambda: _int("RATE_LIMIT_PER_MIN", 30))
    daily_token_budget: int = field(default_factory=lambda: _int("DAILY_TOKEN_BUDGET", 200_000))
    price_in_per_mtok: float = field(default_factory=lambda: _float("LLM_PRICE_IN_PER_MTOK", 0.0))
    price_out_per_mtok: float = field(default_factory=lambda: _float("LLM_PRICE_OUT_PER_MTOK", 0.0))
    llm_timeout_s: int = field(default_factory=lambda: _int("LLM_TIMEOUT_S", 20))
    audit_path: str = field(default_factory=lambda: os.environ.get("AUDIT_PATH", "var/audit.jsonl"))

    # Provider settings. Secrets come from the environment, injected from Key Vault in Azure.
    anthropic_api_key: str = field(default_factory=lambda: os.environ.get("ANTHROPIC_API_KEY", ""))
    anthropic_model: str = field(default_factory=lambda: os.environ.get("ANTHROPIC_MODEL", ""))
    openai_api_key: str = field(default_factory=lambda: os.environ.get("OPENAI_API_KEY", ""))
    openai_model: str = field(default_factory=lambda: os.environ.get("OPENAI_MODEL", ""))
    azure_openai_endpoint: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_ENDPOINT", ""))
    azure_openai_deployment: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_DEPLOYMENT", ""))
    azure_openai_api_version: str = field(default_factory=lambda: os.environ.get("AZURE_OPENAI_API_VERSION", "2024-10-21"))

    @property
    def is_dev(self) -> bool:
        return self.env == "dev"


def get_settings() -> Settings:
    return Settings()
