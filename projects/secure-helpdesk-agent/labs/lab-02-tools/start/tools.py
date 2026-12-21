"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/tools.py.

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

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "helpdesk.json"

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
    # TODO: make policy = ToolPolicy(audit=audit, approval_ttl_s=approval_ttl_s)
    # TODO: register 6 tools with @policy.tool(roles=ANALYSTS, risk=...), each taking ONE args model:
    # TODO: lookup_ticket(TicketArgs) read, search_kb(SearchArgs) read, account_status(UserArgs) read
    # TODO: add_comment(CommentArgs) write, reset_mfa(UserArgs) write, delete_ticket(TicketArgs) forbidden
    # TODO: use 'with store.lock:' and return COPIES of the data (copy.deepcopy), never the real dicts
    # TODO: return policy
    raise NotImplementedError("TODO: write build_policy()")
