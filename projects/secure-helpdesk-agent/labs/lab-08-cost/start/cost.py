"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/cost.py.

Cost and usage: count tokens, put a price on them, and stop at a daily budget per caller.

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
    # TODO: prices are per MILLION tokens: tokens / 1e6 * price, for input and output
    # TODO: round to 6 decimals
    raise NotImplementedError("TODO: write cost_usd()")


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
        # TODO: under the lock: call self._roll(), then return max(0, daily_limit - used so far for this key)
        raise NotImplementedError("TODO: write remaining()")

    def allow(self, key: str) -> bool:
        return self.remaining(key) > 0

    def charge(self, key: str, tokens: int) -> int:
        """Add tokens for this caller. Returns what is left today (0 means stop)."""
        # TODO: refuse negative tokens with ValueError
        # TODO: under the lock: _roll(), add the tokens to self.used[key]
        # TODO: return what is left (never below 0)
        raise NotImplementedError("TODO: write charge()")
