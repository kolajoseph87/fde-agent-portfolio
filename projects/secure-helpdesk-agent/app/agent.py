"""The agent loop: perceive -> plan -> act -> (repeat) -> answer.

Security controls in the loop:
  - user input is checked before the model sees it (guards.check_user_input)
  - every plan from the model is treated as untrusted and checked by tool policy
  - tool output is sanitized field by field, then wrapped as untrusted data
  - hard limit on steps, so a confused or attacked model cannot loop forever
  - every step, block and answer is written to the tamper-evident audit log
  - the final answer is checked for prompt leaks and PII before it is returned
"""

from __future__ import annotations

import json
from typing import Any

from .audit import AuditLog
from .config import Settings
from .guards import (
    GuardError,
    check_output,
    check_user_input,
    find_injection,
    wrap_untrusted,
)
from .llm import Context, Planner, Step
from .tools import HelpdeskStore, ToolDenied, call_tool, tool_catalog

REMOVED = "[REMOVED: possible hidden instructions]"


def sanitize(obj: Any) -> tuple[Any, bool]:
    """Replace any string that looks like an injection. Returns (clean, flagged)."""
    if isinstance(obj, str):
        return (REMOVED, True) if find_injection(obj) else (obj, False)
    if isinstance(obj, dict):
        flagged = False
        out = {}
        for k, v in obj.items():
            out[k], f = sanitize(v)
            flagged |= f
        return out, flagged
    if isinstance(obj, list):
        pairs = [sanitize(v) for v in obj]
        return [p[0] for p in pairs], any(p[1] for p in pairs)
    return obj, False


class Agent:
    def __init__(self, settings: Settings, planner: Planner, store: HelpdeskStore, audit: AuditLog) -> None:
        self.s, self.planner, self.store, self.audit = settings, planner, store, audit

    def run(self, message: str, role: str, actor: str, request_id: str) -> dict[str, Any]:
        try:
            clean = check_user_input(message, self.s.max_input_chars)
        except GuardError as e:
            self.audit.write("input_blocked", actor, request_id, {"reason": str(e), "chars": len(message)})
            return {"answer": str(e), "steps": [], "blocked": True}

        self.audit.write("request", actor, request_id, {"message": clean[:300]})
        ctx = Context(user_message=clean, tools=tool_catalog(role))
        trace: list[dict[str, Any]] = []

        final_plan: dict[str, Any] | None = None
        for _ in range(self.s.max_steps):
            plan = self.planner.next_step(ctx)
            if plan.get("action") != "tool":
                final_plan = plan
                break
            name, args = str(plan.get("tool", "")), plan.get("args") or {}
            if not isinstance(args, dict):
                args = {}
            try:
                outcome = call_tool(self.store, role, actor, name, args)
                outcome, flagged = sanitize(outcome)
                if flagged:
                    self.audit.write("indirect_injection_removed", actor, request_id, {"tool": name})
                event = "approval_requested" if outcome["status"] == "pending_approval" else "tool_call"
                self.audit.write(event, actor, request_id, {"tool": name, "args": args})
            except ToolDenied as e:
                outcome = {"status": "blocked", "tool": name, "reason": str(e)}
                self.audit.write("tool_blocked", actor, request_id, {"tool": name, "args": args, "reason": str(e)})
            text = wrap_untrusted(name, json.dumps(outcome))
            ctx.steps.append(Step(tool=name, args=args, result=text))
            trace.append(outcome)
        else:
            self.audit.write("step_limit_reached", actor, request_id, {"max_steps": self.s.max_steps})

        if final_plan is None:
            answer = "Stopped: step limit reached. A person should review this request."
        else:
            answer = str(final_plan.get("answer", "Done."))
        try:
            answer = check_output(answer)
        except GuardError as e:
            self.audit.write("output_blocked", actor, request_id, {"reason": str(e)})
            answer = str(e)
        self.audit.write("answer", actor, request_id, {"chars": len(answer)})
        return {"answer": answer, "steps": trace, "blocked": False}
