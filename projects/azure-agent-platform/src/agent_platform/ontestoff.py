"""On, test, off: turn an app on, test it, and ALWAYS turn it off again.

scripts/app-test.sh does the same thing in bash with a trap. This version is easy to test.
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
    """Set min replicas back to 0. Try a few times: leaving the app on costs money."""
    failures = 0
    while failures < tries:
        try:
            scale(0)
            return True
        except Exception:  # any error: count it and try again
            failures += 1
    return False


def on_test_off(
    scale: Callable[[int], None],
    wait_ready: Callable[[], bool],
    run_test: Callable[[], int],
) -> TestRun:
    status: RunStatus = "error"
    code: int | None = None
    try:
        scale(1)
        if not wait_ready():
            status = "not-ready"
        else:
            code = run_test()
            status = "passed" if code == 0 else "failed"
    except Exception:  # the app must still be turned off below
        status = "error"
    finally:
        back = scale_back(scale)
    return TestRun(status, code, back)
