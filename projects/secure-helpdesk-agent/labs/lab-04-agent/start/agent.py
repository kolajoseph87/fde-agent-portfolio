"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/agent.py.

The agent loop: perceive -> plan -> act -> (repeat) -> answer.

Every control, in the order it runs (each one is from agent-guardrails or this app):
  1. TokenBudget   - is this caller still within today's token budget?
  2. InputGuard    - normalize the message, limit its length, block known injection
  3. StepBudget    - stop after max steps or max seconds, whatever the model wants
  4. parse_plan    - the model's answer is untrusted input: check its shape
  5. ToolPolicy    - deny by default, strict arguments, writes wait for a person
  6. sanitize      - tool output may hide instructions: remove them, field by field
  7. wrap_untrusted- tell the model that tool output is data, not orders
  8. OutputGuard   - block prompt leaks (canary), redact personal data
  and AuditLog writes every step, block and answer to a hash chain.
"""

from __future__ import annotations

from typing import Any

from agent_guardrails import (
    AuditLog,
    BudgetExceeded,
    GuardError,
    InputGuard,
    OutputGuard,
    StepBudget,
    ToolPolicy,
    sanitize,
    wrap_untrusted,
)

from app.config import Settings
from app.cost import TokenBudget, Usage, cost_usd
from app.llm import CANARY, Context, Planner, Step, make_planner
from app.plan import parse_plan
from app.tools import HelpdeskStore, build_policy

STOPPED = "Stopped: step limit reached. A person should review this request."
OVER_BUDGET = "Your daily usage limit is used up. Try again tomorrow, or ask a lead to raise it."


class Agent:
    def __init__(self, settings: Settings, planner: Planner, policy: ToolPolicy, audit: AuditLog, budget: TokenBudget) -> None:
        self.s, self.planner, self.policy, self.audit, self.budget = settings, planner, policy, audit, budget
        self.input_guard = InputGuard(max_chars=settings.max_input_chars)
        self.output_guard = OutputGuard(canary=CANARY)

    def run(self, message: str, role: str, actor: str, request_id: str) -> dict[str, Any]:
        # TODO: 1. if not self.budget.allow(actor): write 'token_budget_exceeded' and return the OVER_BUDGET dict (reason 'token_budget')
        # TODO: 2. clean = self.input_guard.check(message); on GuardError write 'input_blocked' and return blocked (reason 'input')
        # TODO: 3. write 'request'; make ctx = Context(...) and steps = StepBudget(...)
        # TODO: 4. loop: steps.tick() (BudgetExceeded -> 'step_limit_reached', stop); raw = planner.next_step(ctx); add usage; charge the budget
        # TODO: 5. plan = parse_plan(raw); a final plan ends the loop with its answer
        # TODO: 6. outcome = self.policy.call(...).to_dict(); sanitize it; if flagged write 'indirect_injection_removed'
        # TODO: 7. append Step(..., result=wrap_untrusted(name, outcome)) to ctx.steps and outcome to the trace
        # TODO: 8. after the loop: self.output_guard.check(answer); on GuardError write 'output_blocked'
        # TODO: 9. write 'answer' with the usage, and return {answer, steps, blocked: False, usage}
        raise NotImplementedError("TODO: write run()")


def build_agent(settings: Settings) -> Agent:
    """Wire the whole agent from settings. The API, the evals and the tests all use this."""
    audit = AuditLog(settings.audit_path)
    policy = build_policy(HelpdeskStore(), audit)
    return Agent(settings, make_planner(settings), policy, audit, TokenBudget(settings.daily_token_budget))
