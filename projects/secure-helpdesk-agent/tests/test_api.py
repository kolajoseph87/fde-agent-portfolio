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

    ok = client.post(f"/v1/approvals/{approval_id}", json={"approve": True}, headers=auth(APPROVER2_KEY))
    assert ok.json()["status"] == "executed"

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


def test_fails_closed_without_keys(tmp_path):
    from fastapi.testclient import TestClient

    from app.api import create_app
    from app.config import Settings

    c = TestClient(create_app(Settings(env="test", api_key_hashes={}, audit_path=str(tmp_path / "a.jsonl"))))
    assert c.post("/v1/chat", json={"message": "hi"}, headers=auth("x")).status_code == 503
