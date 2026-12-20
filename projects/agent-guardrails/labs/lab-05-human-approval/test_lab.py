import time

import pytest
from pydantic import Field

from agent_guardrails import AuditLog

LAB_MODULE = "policy"

LAB_MODULE = "policy"


@pytest.fixture
def setup(tmp_path, lab):
    class TicketArgs(lab.StrictArgs):
        ticket_id: str = Field(pattern=r"^\d{4}$")

    audit = AuditLog(tmp_path / "audit.jsonl", sink=None)
    policy = lab.ToolPolicy(audit=audit, approval_ttl_s=60)
    state = {"closed": [], "deleted": []}

    @policy.tool(roles={"agent", "approver"})
    def lookup(a: TicketArgs) -> dict:
        """Look up a ticket."""
        return {"id": a.ticket_id}

    @policy.tool(roles={"agent", "approver"}, risk="write")
    def close(a: TicketArgs) -> str:
        """Close a ticket."""
        state["closed"].append(a.ticket_id)
        return "closed"

    @policy.tool(roles={"agent"}, risk="forbidden")
    def delete(a: TicketArgs) -> str:
        state["deleted"].append(a.ticket_id)
        return "deleted"

    @policy.tool(roles={"agent"})
    def broken(a: TicketArgs) -> str:
        raise RuntimeError("database password is hunter2")

    return policy, audit, state


def test_write_needs_another_approver(setup, lab):
    policy, _, state = setup
    r = policy.call("approver", "bob", "close", {"ticket_id": "1003"})
    assert r.status == "pending_approval" and state["closed"] == []

    with pytest.raises(lab.PolicyError):
        policy.decide(r.approval_id, "bob", "approver", True)      # own request
    with pytest.raises(lab.PolicyError):
        policy.decide(r.approval_id, "alice", "agent", True)       # not an approver role

    done = policy.decide(r.approval_id, "carol", "approver", True)
    assert done.status == "ok" and state["closed"] == ["1003"]

    with pytest.raises(lab.PolicyError):
        policy.decide(r.approval_id, "dave", "approver", True)     # used once only


def test_reject_and_expiry(setup, lab):
    policy, _, state = setup
    r = policy.call("agent", "alice", "close", {"ticket_id": "1004"})
    assert policy.decide(r.approval_id, "carol", "approver", False).status == "blocked"
    assert state["closed"] == []

    r2 = policy.call("agent", "alice", "close", {"ticket_id": "1005"})
    policy.store.get(r2.approval_id).created = time.time() - 120
    assert policy.pending() == []
    with pytest.raises(lab.PolicyError):
        policy.decide(r2.approval_id, "carol", "approver", True)
