"""Before and after: compare two saved reports.

This is how you prove a change made things better:
measure first, make the change, measure the same way again.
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
    failed_before = {f.key for f in before if not f.ok}
    failed_after = {f.key for f in after if not f.ok}
    return Comparison(
        fixed=sorted(failed_before - failed_after),
        still_failing=sorted(failed_before & failed_after),
        new_failures=sorted(failed_after - failed_before),
        before=(sum(f.ok for f in before), len(before)),
        after=(sum(f.ok for f in after), len(after)),
    )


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
