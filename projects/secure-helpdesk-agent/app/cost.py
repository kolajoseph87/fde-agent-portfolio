"""Cost and usage: count tokens, put a price on them, and stop at a daily budget per caller.

An agent can call the model many times per request. Without a limit, one user (or one
attacker, or one loop) can run up a large bill. OWASP LLM10 calls this unbounded consumption.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, date, datetime


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0

    @property
    def total(self) -> int:
        return self.input_tokens + self.output_tokens

    def add(self, other: Usage) -> None:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens


def estimate_tokens(text: str) -> int:
    """Rough rule for English: about 4 characters per token. Real providers report exact counts."""
    return max(1, len(text) // 4)


def cost_usd(usage: Usage, price_in_per_mtok: float, price_out_per_mtok: float) -> float:
    """Prices are per million tokens. They change: set them in settings, never hard-code them."""
    return round(usage.input_tokens / 1e6 * price_in_per_mtok + usage.output_tokens / 1e6 * price_out_per_mtok, 6)


def _today() -> date:
    return datetime.now(UTC).date()


class TokenBudget:
    """Tokens per caller per day (UTC). In memory: one replica only (docs/adr/0001)."""

    def __init__(self, daily_limit: int, clock: Callable[[], date] = _today) -> None:
        self.daily_limit = daily_limit
        self.clock = clock
        self.day = clock()
        self.used: dict[str, int] = {}
        self._lock = threading.Lock()

    def _roll(self) -> None:
        today = self.clock()
        if today != self.day:
            self.day, self.used = today, {}

    def remaining(self, key: str) -> int:
        with self._lock:
            self._roll()
            return max(0, self.daily_limit - self.used.get(key, 0))

    def allow(self, key: str) -> bool:
        return self.remaining(key) > 0

    def charge(self, key: str, tokens: int) -> int:
        """Add tokens for this caller. Returns what is left today (0 means stop)."""
        if tokens < 0:
            raise ValueError("tokens cannot be negative")
        with self._lock:
            self._roll()
            self.used[key] = self.used.get(key, 0) + tokens
            return max(0, self.daily_limit - self.used[key])
