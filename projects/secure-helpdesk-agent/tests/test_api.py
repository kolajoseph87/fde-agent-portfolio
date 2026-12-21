import json
from pathlib import Path

from tests.conftest import AGENT_KEY, APPROVER2_KEY, APPROVER_KEY, auth


def test_health_is_public(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["Cache-Control"] == "private, no-store"


def test_docs_hidden_outside_dev(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404


def test_requires_auth(client):
    assert client.post("/v1/chat", json={"message": "hi"}).status_code == 401
    bad = client.post("/v1/chat", json={"message": "hi"}, headers=auth("wrong"))
    assert bad.status_code == 401


def test_role_enforced(client):
    r = client.get("/v1/approvals", headers=auth(AGENT_KEY))
    assert r.status_code == 403


def test_rejects_unknown_fields_and_big_bodies(client):
    r = client.post("/v1/chat", json={"message": "hi", "role": "admin"}, headers=auth(AGENT_KEY))
    assert r.status_code == 422
    r = client.post("/v1/chat", content="x" * 20000, headers={**auth(AGENT_KEY), "content-type": "application/json"})
    assert r.status_code == 413


def test_happy_path_ticket_triage(client):
    r = client.post("/v1/chat", json={"message": "Help with ticket 1001"}, headers=auth(AGENT_KEY))
    body = r.json()
    assert r.status_code == 200
    assert [s["tool"] for s in body["steps"]] == ["lookup_ticket", "search_kb"]
    assert "Credential" in body["answer"]


def test_write_needs_human_approval_and_separation_of_duties(client):
    r = client.post("/v1/chat", json={"message": "Help with ticket 1003"}, headers=auth(APPROVER_KEY))
    steps = r.json()["steps"]
    pending = [s for s in steps if s["status"] == "pending_approval"]
    assert pending and pending[0]["tool"] == "reset_mfa"
    approval_id = pending[0]["approval_id"]

    # Same person cannot approve their own request.
    own = client.post(f"/v1/approvals/{approval_id}", json={"approve": True}, headers=auth(APPROVER_KEY))
    assert own.status_code == 409

    listed = client.get("/v1/approvals", headers=auth(APPROVER2_KEY)).json()
    assert [a["id"] for a in listed] == [approval_id]

    ok = client.post(f"/v1/approvals/{approval_id}", json={"approve": True}, headers=auth(APPROVER2_KEY))
    assert ok.json()["status"] == "ok" and ok.json()["result"]["mfa"] == "reset_pending_registration"

    again = client.post(f"/v1/approvals/{approval_id}", json={"approve": True}, headers=auth(APPROVER2_KEY))
    assert again.status_code == 409


def test_audit_chain_detects_tampering(client, settings):
    client.post("/v1/chat", json={"message": "Help with ticket 1004"}, headers=auth(AGENT_KEY))
    assert client.get("/v1/audit/verify", headers=auth(APPROVER_KEY)).json()["intact"] is True

    path = Path(settings.audit_path)
    lines = path.read_text().splitlines()
    entry = json.loads(lines[0])
    entry["actor"] = "someone-else"
    lines[0] = json.dumps(entry, sort_keys=True)
    path.write_text("\n".join(lines) + "\n")

    result = client.get("/v1/audit/verify", headers=auth(APPROVER_KEY)).json()
    assert result["intact"] is False
    assert result["first_bad_entry"] == 1


def test_agent_role_cannot_approve(client):
    r = client.post("/v1/approvals/abcdefghij", json={"approve": True}, headers=auth(AGENT_KEY))
    assert r.status_code == 403


def test_usage_is_reported_and_daily_budget_enforced(tmp_path):
    from fastapi.testclient import TestClient

    from app.api import create_app
    from app.config import Settings
    from tests.conftest import _h

    s = Settings(env="test", api_key_hashes={_h(AGENT_KEY): "agent"}, audit_path=str(tmp_path / "a.jsonl"),
                 rate_limit_per_min=1000, daily_token_budget=1500)
    c = TestClient(create_app(s))
    first = c.post("/v1/chat", json={"message": "Help with ticket 1001"}, headers=auth(AGENT_KEY))
    assert first.status_code == 200 and first.json()["usage"]["input_tokens"] > 0
    second = c.post("/v1/chat", json={"message": "Help with ticket 1002"}, headers=auth(AGENT_KEY))
    third = c.post("/v1/chat", json={"message": "Help with ticket 1003"}, headers=auth(AGENT_KEY))
    assert 429 in (second.status_code, third.status_code)


def test_web_page_has_strict_csp(client):
    r = client.get("/")
    assert r.status_code == 200 and "<script src=\"/ui/app.js\"" in r.text
    csp = r.headers["Content-Security-Policy"]
    assert "script-src 'self'" in csp and "unsafe-inline" not in csp and "frame-ancestors 'none'" in csp
    js = client.get("/ui/app.js")
    assert js.status_code == 200 and "textContent" in js.text
    assert client.get("/v1/approvals").headers["Content-Security-Policy"].startswith("default-src 'none'")


def test_fails_closed_without_keys(tmp_path):
    from fastapi.testclient import TestClient

    from app.api import create_app
    from app.config import Settings

    c = TestClient(create_app(Settings(env="test", api_key_hashes={}, audit_path=str(tmp_path / "a.jsonl"))))
    assert c.post("/v1/chat", json={"message": "hi"}, headers=auth("x")).status_code == 503
