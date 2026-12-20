
import pytest
from pydantic import Field

from agent_guardrails import AuditLog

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


def test_read_runs(setup, lab):
    policy, _, _ = setup
    r = policy.call("agent", "alice", "lookup", {"ticket_id": "1001"})
    assert r.status == "ok" and r.result == {"id": "1001"}


def test_deny_by_default_unknown_role_and_tool(setup, lab):
    policy, _, _ = setup
    assert policy.call("guest", "x", "lookup", {"ticket_id": "1001"}).status == "blocked"
    assert policy.call("agent", "x", "drop_tables", {}).status == "blocked"


def test_forbidden_never_runs_and_is_hidden(setup, lab):
    policy, audit, state = setup
    assert policy.call("agent", "x", "delete", {"ticket_id": "1001"}).status == "blocked"
    assert state["deleted"] == []
    assert "delete" not in [t["name"] for t in policy.catalog("agent")]
    assert any(e["event"] == "tool_blocked" for e in audit.events())


@pytest.mark.parametrize("bad", [{"ticket_id": "1"}, {"ticket_id": "1001", "admin": True}, {}, "1001", None])
def test_bad_arguments_blocked(setup, bad):
    policy, _, _ = setup
    assert policy.call("agent", "x", "lookup", bad).status == "blocked"


def test_tool_error_does_not_leak(setup, lab):
    policy, _, _ = setup
    r = policy.call("agent", "x", "broken", {"ticket_id": "1001"})
    assert r.status == "error" and "hunter2" not in str(r.to_dict())


def test_decorator_needs_pydantic_arg(lab):
    p = lab.ToolPolicy()
    with pytest.raises(TypeError):
        @p.tool(roles={"agent"})
        def bad(x: int) -> int:
            return x


def test_catalog_marks_write_tools(setup, lab):
    policy, _, _ = setup
    cat = {t["name"]: t for t in policy.catalog("agent")}
    assert "needs human approval" in cat["close"]["description"]
    assert cat["lookup"]["parameters"]["properties"]["ticket_id"]["pattern"] == r"^\d{4}$"
