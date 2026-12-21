"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/evals.py.

Evals: is the agent GOOD, not just safe?

Red-team tests prove attacks are stopped. Evals prove normal work gets done:
for each case in evals/cases.json we check the tools the agent used, words that must be
in the answer, and whether it was (or was not) blocked. The pass rate is the number
to watch when you change the prompt, the model or the tools.

Run:
    python -m app.evals              (fails if the pass rate is under 90%)
    python -m app.evals --min 1.0
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CASES_FILE = Path(__file__).resolve().parent.parent / "evals" / "cases.json"


@dataclass(frozen=True)
class CaseResult:
    id: str
    tools_ok: bool
    answer_ok: bool
    blocked_ok: bool
    detail: str = ""

    @property
    def passed(self) -> bool:
        return self.tools_ok and self.answer_ok and self.blocked_ok


def score_case(case: dict[str, Any], result: dict[str, Any]) -> CaseResult:
    # TODO: tools = the 'tool' of each step; tools_ok means tools == case['expect_tools']
    # TODO: answer_ok: every word in case.get('expect_in_answer', []) is in the answer (ignore upper/lower case)
    # TODO: blocked_ok: bool(result['blocked']) == bool(case.get('expect_blocked', False))
    # TODO: return CaseResult(id, tools_ok, answer_ok, blocked_ok, detail)
    raise NotImplementedError("TODO: write score_case()")


def pass_rate(results: list[CaseResult]) -> float:
    # TODO: the share of results that passed, from 0 to 1; return 0.0 for an empty list
    raise NotImplementedError("TODO: write pass_rate()")


def load_cases(path: Path = CASES_FILE) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("cases file must be a JSON list")
    return [c for c in data if isinstance(c, dict)]


def run_cases(cases: list[dict[str, Any]]) -> list[CaseResult]:
    """Run every case on a fresh agent with the mock model (or the model set in LLM_PROVIDER)."""
    from .agent import build_agent
    from .config import Settings

    out = []
    with tempfile.TemporaryDirectory() as tmp:
        for i, case in enumerate(cases):
            agent = build_agent(Settings(env="test", audit_path=str(Path(tmp) / f"audit-{i}.jsonl")))
            result = agent.run(str(case["message"]), str(case.get("role", "agent")), f"eval:{i}", f"eval-{i}")
            out.append(score_case(case, result))
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="app.evals")
    p.add_argument("--min", type=float, default=0.9, help="lowest pass rate that is OK (0 to 1)")
    args = p.parse_args(argv)
    results = run_cases(load_cases())
    for r in results:
        print(f"[{'PASS' if r.passed else 'FAIL'}] {r.id}{'  ' + r.detail if r.detail else ''}")
    rate = pass_rate(results)
    print(f"\nPass rate: {rate:.0%} ({sum(r.passed for r in results)} of {len(results)}). Minimum: {args.min:.0%}")
    return 0 if rate >= args.min else 1


if __name__ == "__main__":
    sys.exit(main())
