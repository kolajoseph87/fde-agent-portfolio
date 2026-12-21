"""Lab 08: on, test, off.

Fill in every TODO. The answer is in src/agent_platform/ontestoff.py.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

RunStatus = Literal["passed", "failed", "not-ready", "error"]
SCALE_BACK_TRIES = 3


@dataclass(frozen=True)
class TestRun:
    status: RunStatus
    exit_code: int | None
    scaled_back: bool


def scale_back(scale: Callable[[int], None], tries: int = SCALE_BACK_TRIES) -> bool:
    """TODO: call scale(0). If it raises, try again, up to `tries` times in total.
    Return True as soon as it works, False if every try failed.
    """
    raise NotImplementedError("TODO: scale_back")


def on_test_off(
    scale: Callable[[int], None],
    wait_ready: Callable[[], bool],
    run_test: Callable[[], int],
) -> TestRun:
    """TODO, in this order:
    1. scale(1)
    2. if wait_ready() is False: status "not-ready" and do NOT run the test
    3. else run_test(): exit code 0 -> "passed", anything else -> "failed"
    4. any exception in steps 1 to 3 -> status "error"
    5. ALWAYS (use finally): scaled_back = scale_back(scale)
    Return TestRun(status, exit_code, scaled_back).
    """
    raise NotImplementedError("TODO: on_test_off")
