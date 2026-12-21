"""Lab 10: before and after. Prove that a change made things better.

Fill in the TODO. The answer is in src/agent_platform/compare.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from agent_platform.findings import Finding


@dataclass(frozen=True)
class Comparison:
    fixed: list[str]          # failed before, OK after
    still_failing: list[str]  # failed before and after
    new_failures: list[str]   # OK before (or not checked), failed after: a regression
    before: tuple[int, int]   # (ok, total)
    after: tuple[int, int]

    @property
    def regressed(self) -> bool:
        return bool(self.new_failures)


def compare(before: list[Finding], after: list[Finding]) -> Comparison:
    """TODO:
    1. failed_before = the set of f.key for findings in `before` that are not ok. Same for after.
    2. fixed = failed_before minus failed_after; still_failing = both; new_failures = failed_after minus failed_before.
    3. Sort each list, so the output is always in the same order.
    4. before and after = (number ok, total).
    """
    raise NotImplementedError("TODO: compare")


def render(c: Comparison) -> str:
    lines = [
        f"Before: {c.before[0]} of {c.before[1]} OK",
        f"After:  {c.after[0]} of {c.after[1]} OK",
        "",
        f"Fixed ({len(c.fixed)}):",
        *[f"  + {k}" for k in c.fixed],
        f"Still failing ({len(c.still_failing)}):",
        *[f"  - {k}" for k in c.still_failing],
        f"New failures ({len(c.new_failures)}):",
        *[f"  ! {k}" for k in c.new_failures],
    ]
    return "\n".join(lines)
