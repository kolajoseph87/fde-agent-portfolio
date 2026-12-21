"""Lab 08: build the limits. Run: python -m pytest labs/lab-08-limits -q"""

from __future__ import annotations

import threading
import time
from collections import defaultdict, deque


class BudgetExceeded(RuntimeError):
    """The agent hit its step or time limit. Hand the task to a person."""


class StepBudget:
    """Use one per request. Call tick() before every model or tool step."""

    def __init__(self, max_steps: int = 5, max_seconds: float = 60.0) -> None:
        self.max_steps, self.max_seconds = max_steps, max_seconds
        self.steps = 0
        self.start = time.monotonic()  # monotonic: a clock that never jumps back

    def tick(self) -> None:
        """Step 1. TODO:
        1. Add 1 to self.steps
        2. If self.steps > self.max_steps: raise BudgetExceeded(f"Step limit reached ({self.max_steps}).")
        3. If time.monotonic() - self.start > self.max_seconds: raise BudgetExceeded(f"Time limit reached ({self.max_seconds:.0f}s).")
        """
        raise NotImplementedError("TODO: write tick()")


class RateLimiter:
    """Allow at most `limit` calls per key in any `window_s` seconds (a sliding window)."""

    def __init__(self, limit: int, window_s: float = 60.0) -> None:
        self.limit, self.window = limit, window_s
        self._hits: dict[str, deque[float]] = defaultdict(deque)  # key -> times of recent calls
        self._lock = threading.Lock()

    def allow(self, key: str) -> bool:
        """Step 2. TODO, inside `with self._lock:`
        1. now = time.monotonic(); q = self._hits[key]
        2. Drop old times from the left: while q and now - q[0] >= self.window: q.popleft()
        3. If len(q) >= self.limit: return False
        4. q.append(now) and return True
        """
        raise NotImplementedError("TODO: write allow()")
