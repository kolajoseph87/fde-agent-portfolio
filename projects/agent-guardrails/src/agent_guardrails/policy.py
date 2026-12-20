"""Tool policy: the main control that limits what an agent can do.

Rules, enforced in code no matter what the model asks for:
  1. Deny by default. A tool runs only if the caller's role is listed for it.
  2. Every argument is checked against a strict Pydantic schema.
  3. risk="read"   -> runs now.
     risk="write"  -> never runs now; it becomes an approval request.
     risk="forbidden" -> registered (so attempts are seen and logged) but never runs.
  4. Approvals: only approver roles, never the person who asked (separation of
     duties), each request used once, and requests expire.
"""

from __future__ import annotations

import inspect
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Literal, Protocol

from pydantic import BaseModel, ConfigDict, ValidationError

from .audit import AuditLog

Risk = Literal["read", "write", "forbidden"]


class StrictArgs(BaseModel):
    """Base class for tool arguments: unknown fields are rejected, strings trimmed."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[BaseModel]
    func: Callable[[Any], Any]
    roles: frozenset[str]
    risk: Risk = "read"


@dataclass
class CallResult:
    status: Literal["ok", "pending_approval", "blocked", "error"]
    tool: str
    result: Any = None
    approval_id: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if v is not None}


@dataclass
class Approval:
    id: str
    tool: str
    args: dict[str, Any]
    requested_by: str
    created: float
    status: Literal["pending", "approved", "rejected", "expired"] = "pending"
    decided_by: str | None = None


class ApprovalStore(Protocol):
    def put(self, a: Approval) -> None: ...
    def get(self, approval_id: str) -> Approval | None: ...
    def pending(self) -> list[Approval]: ...


@dataclass
class MemoryApprovalStore:
    """In-memory store. For more than one replica, implement ApprovalStore on a database."""

    _items: dict[str, Approval] = field(default_factory=dict)

    def put(self, a: Approval) -> None:
        self._items[a.id] = a

    def get(self, approval_id: str) -> Approval | None:
        return self._items.get(approval_id)

    def pending(self) -> list[Approval]:
        return [a for a in self._items.values() if a.status == "pending"]


class PolicyError(Exception):
    """An approval decision was refused. Message is safe to show."""


class ToolPolicy:
    def __init__(
        self,
        audit: AuditLog | None = None,
        store: ApprovalStore | None = None,
        approver_roles: frozenset[str] = frozenset({"approver"}),
        approval_ttl_s: int = 3600,
    ) -> None:
        self.audit = audit
        self.store: ApprovalStore = store or MemoryApprovalStore()
        self.approver_roles = approver_roles
        self.ttl = approval_ttl_s
        self.tools: dict[str, Tool] = {}
        self._lock = threading.Lock()

    # ---------------------------------------------------------------- register
    def register(self, tool: Tool) -> Tool:
        if tool.name in self.tools:
            raise ValueError(f"Tool '{tool.name}' is already registered.")
        self.tools[tool.name] = tool
        return tool

    def tool(
        self,
        *,
        roles: set[str] | frozenset[str],
        risk: Risk = "read",
        name: str | None = None,
        description: str | None = None,
    ) -> Callable[[Callable[[Any], Any]], Callable[[Any], Any]]:
        """Decorator. The function takes one argument: a Pydantic model of its inputs."""

        def wrap(func: Callable[[Any], Any]) -> Callable[[Any], Any]:
            params = list(inspect.signature(func).parameters.values())
            hints = inspect.get_annotations(func, eval_str=True)
            if len(params) != 1 or not (inspect.isclass(hints.get(params[0].name)) and issubclass(hints[params[0].name], BaseModel)):
                raise TypeError(f"{func.__name__} must take exactly one Pydantic model argument.")
            self.register(
                Tool(
                    name=name or func.__name__,
                    description=description or (inspect.getdoc(func) or "").split("\n")[0],
                    args=hints[params[0].name],
                    func=func,
                    roles=frozenset(roles),
                    risk=risk,
                )
            )
            return func

        return wrap

    def catalog(self, role: str) -> list[dict[str, Any]]:
        """Tools to show the model: only those this role may use. Forbidden tools are never shown."""
        return [
            {
                "name": t.name,
                "description": t.description + (" (needs human approval)" if t.risk == "write" else ""),
                "parameters": t.args.model_json_schema(),
            }
            for t in self.tools.values()
            if role in t.roles and t.risk != "forbidden"
        ]

    # -------------------------------------------------------------------- call
    def _log(self, event: str, actor: str, request_id: str, **data: Any) -> None:
        if self.audit:
            self.audit.write(event, actor, request_id, **data)

    def call(self, role: str, actor: str, name: str, args: Any, request_id: str = "") -> CallResult:
        tool = self.tools.get(name)
        if tool is None:
            self._log("tool_blocked", actor, request_id, tool=name, reason="unknown tool")
            return CallResult("blocked", name, reason=f"Unknown tool '{name}'.")
        if tool.risk == "forbidden" or role not in tool.roles:
            self._log("tool_blocked", actor, request_id, tool=name, role=role, reason="not allowed")
            return CallResult("blocked", name, reason=f"Tool '{name}' is not allowed for role '{role}'.")
        if not isinstance(args, dict):
            args = {}
        try:
            parsed = tool.args.model_validate(args)
        except ValidationError as e:
            self._log("tool_blocked", actor, request_id, tool=name, reason="invalid arguments", problems=e.error_count())
            return CallResult("blocked", name, reason=f"Invalid arguments for '{name}' ({e.error_count()} problem(s)).")

        if tool.risk == "write":
            return self._request_approval(tool, parsed, actor, request_id)

        try:
            result = tool.func(parsed)
        except Exception as e:  # tool errors never crash the agent or leak internals
            self._log("tool_error", actor, request_id, tool=name, error=type(e).__name__)
            return CallResult("error", name, reason="The tool failed. Try again or ask a person.")
        self._log("tool_call", actor, request_id, tool=name, args=parsed.model_dump())
        return CallResult("ok", name, result=result)

    # --------------------------------------------------------------- approvals
    def _request_approval(self, tool: Tool, parsed: BaseModel, actor: str, request_id: str) -> CallResult:
        """Save a change request for a person to approve. Nothing runs yet."""
        a = Approval(id=secrets.token_urlsafe(16), tool=tool.name, args=parsed.model_dump(), requested_by=actor, created=time.time())
        with self._lock:
            self.store.put(a)
        self._log("approval_requested", actor, request_id, tool=tool.name, approval_id=a.id, args=a.args)
        return CallResult("pending_approval", tool.name, approval_id=a.id, result={"args": a.args})

    def pending(self) -> list[Approval]:
        now = time.time()
        with self._lock:
            out = []
            for a in self.store.pending():
                if now - a.created > self.ttl:
                    a.status = "expired"
                    self.store.put(a)
                else:
                    out.append(a)
            return out

    def decide(self, approval_id: str, approver: str, approver_role: str, approve: bool, request_id: str = "") -> CallResult:
        with self._lock:
            a = self.store.get(approval_id)
            if approver_role not in self.approver_roles:
                raise PolicyError("Your role cannot approve requests.")
            if a is None or a.status != "pending":
                raise PolicyError("Approval request not found or already decided.")
            if time.time() - a.created > self.ttl:
                a.status = "expired"
                self.store.put(a)
                raise PolicyError("Approval request has expired.")
            if a.requested_by == approver:
                raise PolicyError("You cannot approve your own request (separation of duties).")
            a.status, a.decided_by = ("approved" if approve else "rejected"), approver
            self.store.put(a)
        self._log("approval_decided", approver, request_id, approval_id=a.id, tool=a.tool, status=a.status)
        if not approve:
            return CallResult("blocked", a.tool, reason="Rejected by approver.")
        tool = self.tools[a.tool]
        try:
            result = tool.func(tool.args.model_validate(a.args))
        except Exception as e:
            self._log("tool_error", approver, request_id, tool=a.tool, error=type(e).__name__)
            return CallResult("error", a.tool, reason="The tool failed after approval.")
        self._log("tool_call", approver, request_id, tool=a.tool, args=a.args, approval_id=a.id)
        return CallResult("ok", a.tool, result=result)
