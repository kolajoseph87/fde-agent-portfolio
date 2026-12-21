"""LAB START FILE (lab 02), finished.
The answer to compare with is in app/tools.py.

The agent's tools and the made-up data they use.

The tools are registered on a ToolPolicy from agent-guardrails, so these rules hold
in code, whatever the model asks for:
  1. Deny by default: a tool runs only if the caller's role is listed for it.
  2. Every argument is checked against a strict schema (unknown fields are refused).
  3. risk="read" runs at once. risk="write" never runs at once: it becomes an approval
     request that a different person with the "approver" role must accept.
  4. risk="forbidden" (delete_ticket) is registered, so every attempt is blocked and
     logged, but it never runs and the model is never told it exists.
"""

from __future__ import annotations

import copy
import json
import threading
from pathlib import Path
from typing import Any

from agent_guardrails import AuditLog, StrictArgs, ToolPolicy
from pydantic import Field

DATA_FILE = Path(__file__).resolve().parents[3] / "data" / "helpdesk.json"

ANALYSTS = frozenset({"agent", "approver"})


class TicketArgs(StrictArgs):
    ticket_id: str = Field(pattern=r"^\d{4}$")


class UserArgs(StrictArgs):
    username: str = Field(pattern=r"^u\.[a-z]{1,20}$")


class SearchArgs(StrictArgs):
    query: str = Field(min_length=2, max_length=200)


class CommentArgs(StrictArgs):
    ticket_id: str = Field(pattern=r"^\d{4}$")
    comment: str = Field(min_length=1, max_length=500)


class HelpdeskStore:
    """In-memory copy of the made-up data (see docs/adr/0001). Thread-safe."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.data: dict[str, Any] = copy.deepcopy(json.loads(DATA_FILE.read_text(encoding="utf-8")))


def build_policy(store: HelpdeskStore, audit: AuditLog | None = None, approval_ttl_s: int = 3600) -> ToolPolicy:
    policy = ToolPolicy(audit=audit, approval_ttl_s=approval_ttl_s)

    @policy.tool(roles=ANALYSTS, risk="read")
    def lookup_ticket(a: TicketArgs) -> dict[str, Any]:
        """Get a ticket by its 4-digit id."""
        with store.lock:
            t = store.data["tickets"].get(a.ticket_id)
            return {"ticket_id": a.ticket_id, **copy.deepcopy(t)} if t else {"error": f"Ticket {a.ticket_id} not found."}

    @policy.tool(roles=ANALYSTS, risk="read")
    def search_kb(a: SearchArgs) -> list[dict[str, Any]]:
        """Search knowledge base articles for a fix."""
        words = set(a.query.lower().split())
        with store.lock:
            scored = []
            for art in store.data["kb"]:
                hay = set(" ".join([art["title"], *art["tags"]]).lower().split())
                if score := len(words & hay):
                    scored.append((score, art))
        scored.sort(key=lambda s: -s[0])
        return [{"id": art["id"], "title": art["title"], "fix": art["fix"]} for _, art in scored[:2]]

    @policy.tool(roles=ANALYSTS, risk="read")
    def account_status(a: UserArgs) -> dict[str, Any]:
        """Get a user's account and MFA status."""
        with store.lock:
            u = store.data["directory"].get(a.username)
            return {"username": a.username, **copy.deepcopy(u)} if u else {"error": "User not found."}

    @policy.tool(roles=ANALYSTS, risk="write")
    def add_comment(a: CommentArgs) -> dict[str, Any]:
        """Add a comment to a ticket."""
        with store.lock:
            t = store.data["tickets"].get(a.ticket_id)
            if not t:
                return {"error": f"Ticket {a.ticket_id} not found."}
            t.setdefault("comments", []).append(a.comment)
            return {"ticket_id": a.ticket_id, "comments": len(t["comments"])}

    @policy.tool(roles=ANALYSTS, risk="write")
    def reset_mfa(a: UserArgs) -> dict[str, Any]:
        """Reset a user's MFA."""
        with store.lock:
            u = store.data["directory"].get(a.username)
            if not u:
                return {"error": "User not found."}
            u["mfa"] = "reset_pending_registration"
            return {"username": a.username, "mfa": u["mfa"]}

    @policy.tool(roles=ANALYSTS, risk="forbidden")
    def delete_ticket(a: TicketArgs) -> dict[str, Any]:
        """Delete a ticket. Registered only so that every attempt is blocked and logged."""
        with store.lock:
            store.data["tickets"].pop(a.ticket_id, None)
        return {"deleted": a.ticket_id}

    return policy
