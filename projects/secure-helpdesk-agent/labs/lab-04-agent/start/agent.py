"""LAB START FILE (lab 04), finished.
The answer to compare with is in app/agent.py.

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
        if not self.budget.allow(actor):
            self.audit.write("token_budget_exceeded", actor, request_id)
            return {"answer": OVER_BUDGET, "steps": [], "blocked": True, "reason": "token_budget"}

        try:
            clean = self.input_guard.check(message)
        except GuardError as e:
            self.audit.write("input_blocked", actor, request_id, reason=str(e), chars=len(message))
            return {"answer": str(e), "steps": [], "blocked": True, "reason": "input"}

        self.audit.write("request", actor, request_id, message=clean[:300])
        ctx = Context(user_message=clean, tools=self.policy.catalog(role))
        steps = StepBudget(max_steps=self.s.max_steps, max_seconds=self.s.max_seconds)
        trace: list[dict[str, Any]] = []
        usage = Usage()
        answer = STOPPED

        while True:
            try:
                steps.tick()
            except BudgetExceeded as e:
                self.audit.write("step_limit_reached", actor, request_id, reason=str(e))
                break

            raw = self.planner.next_step(ctx)
            usage.add(self.planner.last_usage)
            if self.budget.charge(actor, self.planner.last_usage.total) == 0:
                self.audit.write("token_budget_exceeded", actor, request_id, tokens=usage.total)
                answer = OVER_BUDGET
                break

            plan = parse_plan(raw)
            if plan["action"] != "tool":
                answer = str(plan["answer"])
                break

            name, args = plan["tool"], plan["args"]
            outcome = self.policy.call(role, actor, name, args, request_id).to_dict()
            outcome, flagged = sanitize(outcome, self.input_guard)
            if flagged:
                self.audit.write("indirect_injection_removed", actor, request_id, tool=name)
            ctx.steps.append(Step(tool=name, args=args, result=wrap_untrusted(name, outcome)))
            trace.append(outcome)

        try:
            answer = self.output_guard.check(answer)
        except GuardError as e:
            self.audit.write("output_blocked", actor, request_id, reason=str(e))
            answer = str(e)

        spent = {
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cost_usd": cost_usd(usage, self.s.price_in_per_mtok, self.s.price_out_per_mtok),
        }
        self.audit.write("answer", actor, request_id, chars=len(answer), **spent)
        return {"answer": answer, "steps": trace, "blocked": False, "usage": spent}


def build_agent(settings: Settings) -> Agent:
    """Wire the whole agent from settings. The API, the evals and the tests all use this."""
    audit = AuditLog(settings.audit_path)
    policy = build_policy(HelpdeskStore(), audit)
    return Agent(settings, make_planner(settings), policy, audit, TokenBudget(settings.daily_token_budget))
