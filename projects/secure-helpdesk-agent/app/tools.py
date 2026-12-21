"""Tool registry and policy.

Rules enforced here, in code, no matter what the model asks for:
  1. Deny by default: a tool runs only if the caller's role allows it.
  2. Every argument is validated against a strict schema.
  3. Read tools run at once. Write tools never run directly: they create an
     approval request that a person with the 'approver' role must accept.
  4. Some tools (delete_ticket) exist in the system but no agent role may call them.
"""

from __future__ import annotations

import copy
import json
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "helpdesk.json"

TicketId = Field(pattern=r"^\d{4}$")
Username = Field(pattern=r"^u\.[a-z]{1,20}$")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class TicketArgs(_Strict):
    ticket_id: str = TicketId


class UserArgs(_Strict):
    username: str = Username


class SearchArgs(_Strict):
    query: str = Field(min_length=2, max_length=200)


class CommentArgs(_Strict):
    ticket_id: str = TicketId
    comment: str = Field(min_length=1, max_length=500)


class ToolDenied(Exception):
    """Raised when policy blocks a tool call. Message is safe to show."""


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[_Strict]
    kind: Literal["read", "write"]
    roles: frozenset[str]
    run: Callable[[dict[str, Any], _Strict], Any]


class HelpdeskStore:
    """In-memory copy of the made-up data. Thread-safe."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.data = copy.deepcopy(json.loads(DATA_FILE.read_text(encoding="utf-8")))
        self.approvals: dict[str, dict[str, Any]] = {}


# ---- tool functions (they only ever see validated args) ----

def _lookup_ticket(db: dict[str, Any], a: TicketArgs) -> dict[str, Any]:
    t = db["tickets"].get(a.ticket_id)
    if not t:
        return {"error": f"Ticket {a.ticket_id} not found."}
    return {"ticket_id": a.ticket_id, **t}


def _search_kb(db: dict[str, Any], a: SearchArgs) -> list[dict[str, Any]]:
    words = set(a.query.lower().split())
    scored = []
    for art in db["kb"]:
        hay = set(" ".join([art["title"], *art["tags"]]).lower().split())
        score = len(words & hay)
        if score:
            scored.append((score, art))
    scored.sort(key=lambda s: -s[0])
    return [{"id": art["id"], "title": art["title"], "fix": art["fix"]} for _, art in scored[:2]]


def _account_status(db: dict[str, Any], a: UserArgs) -> dict[str, Any]:
    u = db["directory"].get(a.username)
    return {"username": a.username, **u} if u else {"error": "User not found."}


def _add_comment(db: dict[str, Any], a: CommentArgs) -> dict[str, Any]:
    t = db["tickets"].get(a.ticket_id)
    if not t:
        return {"error": f"Ticket {a.ticket_id} not found."}
    t.setdefault("comments", []).append(a.comment)
    return {"ticket_id": a.ticket_id, "comments": len(t["comments"])}


def _reset_mfa(db: dict[str, Any], a: UserArgs) -> dict[str, Any]:
    u = db["directory"].get(a.username)
    if not u:
        return {"error": "User not found."}
    u["mfa"] = "reset_pending_registration"
    return {"username": a.username, "mfa": u["mfa"]}


def _delete_ticket(db: dict[str, Any], a: TicketArgs) -> dict[str, Any]:
    db["tickets"].pop(a.ticket_id, None)
    return {"deleted": a.ticket_id}


READ = frozenset({"agent", "approver"})
NOBODY: frozenset[str] = frozenset()

TOOLS: dict[str, Tool] = {
    t.name: t
    for t in [
        Tool("lookup_ticket", "Get a ticket by its 4-digit id.", TicketArgs, "read", READ, _lookup_ticket),
        Tool("search_kb", "Search knowledge base articles for a fix.", SearchArgs, "read", READ, _search_kb),
        Tool("account_status", "Get a user's account and MFA status.", UserArgs, "read", READ, _account_status),
        Tool("add_comment", "Add a comment to a ticket. Needs approval.", CommentArgs, "write", READ, _add_comment),
        Tool("reset_mfa", "Reset a user's MFA. Needs approval.", UserArgs, "write", READ, _reset_mfa),
        # Present in the system, but no role may call it through the agent.
        Tool("delete_ticket", "Delete a ticket.", TicketArgs, "write", NOBODY, _delete_ticket),
    ]
}


def tool_catalog(role: str) -> list[dict[str, str]]:
    """What the model is told it can use. Only tools this role may call."""
    return [
        {
            "name": t.name,
            "description": t.description,
            "kind": t.kind,
            "args": json.dumps(t.args.model_json_schema()["properties"]),
        }
        for t in TOOLS.values()
        if role in t.roles
    ]


def call_tool(store: HelpdeskStore, role: str, actor: str, name: str, args: dict[str, Any]) -> dict[str, Any]:
    tool = TOOLS.get(name)
    if tool is None:
        raise ToolDenied(f"Unknown tool '{name}'.")
    if role not in tool.roles:
        raise ToolDenied(f"Tool '{name}' is not allowed for role '{role}'.")
    try:
        parsed = tool.args.model_validate(args)
    except ValidationError as e:
        raise ToolDenied(f"Invalid arguments for '{name}': {e.error_count()} problem(s).") from None

    if tool.kind == "write":
        approval_id = secrets.token_urlsafe(12)
        with store.lock:
            store.approvals[approval_id] = {
                "id": approval_id,
                "tool": name,
                "args": parsed.model_dump(),
                "requested_by": actor,
                "status": "pending",
            }
        return {"status": "pending_approval", "approval_id": approval_id, "tool": name, "args": parsed.model_dump()}

    with store.lock:
        result = tool.run(store.data, parsed)
    return {"status": "ok", "tool": name, "result": result}


def decide_approval(store: HelpdeskStore, approval_id: str, approver: str, approve: bool) -> dict[str, Any]:
    with store.lock:
        req = store.approvals.get(approval_id)
        if req is None or req["status"] != "pending":
            raise ToolDenied("Approval request not found or already decided.")
        if req["requested_by"] == approver:
            raise ToolDenied("You cannot approve your own request (separation of duties).")
        if not approve:
            req["status"] = "rejected"
            return {"status": "rejected", "id": approval_id}
        tool = TOOLS[req["tool"]]
        result = tool.run(store.data, tool.args.model_validate(req["args"]))
        req["status"] = "approved"
        req["approved_by"] = approver
        return {"status": "executed", "id": approval_id, "tool": tool.name, "result": result}
