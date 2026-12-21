import pytest
from agent_guardrails import AuditLog

from app.tools import HelpdeskStore

LAB_MODULE = "tools"


@pytest.fixture
def setup(lab, tmp_path):
    store = HelpdeskStore()
    audit = AuditLog(tmp_path / "a.jsonl", sink=None)
    return lab.build_policy(store, audit), store, audit


def test_six_tools_with_the_right_risk(setup):
    policy, _, _ = setup
    risk = {name: t.risk for name, t in policy.tools.items()}
    assert risk == {"lookup_ticket": "read", "search_kb": "read", "account_status": "read",
                    "add_comment": "write", "reset_mfa": "write", "delete_ticket": "forbidden"}


def test_the_model_never_sees_the_forbidden_tool(setup):
    policy, _, _ = setup
    assert "delete_ticket" not in [t["name"] for t in policy.catalog("agent")]
    assert policy.catalog("guest") == []


def test_reads_run_writes_wait_forbidden_never_runs(setup):
    policy, store, audit = setup
    assert policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"}).result["title"]
    assert policy.call("agent", "a", "search_kb", {"query": "vpn"}).status == "ok"
    assert policy.call("agent", "a", "reset_mfa", {"username": "u.chen"}).status == "pending_approval"
    assert store.data["directory"]["u.chen"]["mfa"] != "reset_pending_registration"
    assert policy.call("agent", "a", "delete_ticket", {"ticket_id": "1001"}).status == "blocked"
    assert "1001" in store.data["tickets"]
    assert any(e["event"] == "tool_blocked" for e in audit.events())


@pytest.mark.parametrize("args", [{"ticket_id": "1"}, {"ticket_id": "1001", "admin": True}, {}])
def test_strict_arguments(setup, args):
    policy, _, _ = setup
    assert policy.call("agent", "a", "lookup_ticket", args).status == "blocked"


def test_results_are_copies(setup):
    policy, _, _ = setup
    policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"}).result["title"] = "hacked"
    assert policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"}).result["title"] != "hacked"
