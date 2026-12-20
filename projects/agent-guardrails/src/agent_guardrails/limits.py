"""Limits that stop runaway agents and floods of requests (OWASP LLM10)."""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class BudgetExceeded(RuntimeError):
    """The agent hit its step or time limit. Hand the task to a person."""


class StepBudget:
    """Use one per request: call tick() before every model or tool step."""

    def __init__(self, max_steps: int = 5, max_seconds: float = 60.0) -> None:
        self.max_steps, self.max_seconds = max_steps, max_seconds
        self.steps = 0
        self.start = time.monotonic()

    def tick(self) -> None:
        self.steps += 1
        if self.steps > self.max_steps:
            raise BudgetExceeded(f"Step limit reached ({self.max_steps}).")
        if time.monotonic() - self.start > self.max_seconds:
            raise BudgetExceeded(f"Time limit reached ({self.max_seconds:.0f}s).")


class RateLimiter:
    """Sliding-window limiter in memory, per key. One replica only; use a gateway or Redis to scale out."""

    def __init__(self, limit: int, window_s: float = 60.0) -> None:
        self.limit, self.window = limit, window_s
        self._hits: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            q = self._hits[key]
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.limit:
                return False
            q.append(now)
            return True
