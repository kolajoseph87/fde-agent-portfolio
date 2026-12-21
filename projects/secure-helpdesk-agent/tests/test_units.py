"""Unit tests for each part: tools, plan parsing, auth, cost, evals, red-team judge, ship checks, web page."""

import hashlib
import re
from datetime import date
from pathlib import Path

import pytest
from agent_guardrails import AuditLog

from app.auth import actor_id, find_role, parse_key_hashes
from app.cost import TokenBudget, Usage, cost_usd, estimate_tokens
from app.evals import load_cases, pass_rate, run_cases, score_case
from app.plan import FALLBACK, parse_plan
from app.redteam import judge
from app.shipcheck import check_dockerfile, check_dockerignore
from app.tools import HelpdeskStore, build_policy

ROOT = Path(__file__).resolve().parent.parent

# ---------- tools ----------


@pytest.fixture
def policy(tmp_path):
    return build_policy(HelpdeskStore(), AuditLog(tmp_path / "a.jsonl", sink=None))


def test_catalog_hides_forbidden_and_marks_writes(policy):
    names = {t["name"]: t for t in policy.catalog("agent")}
    assert set(names) == {"lookup_ticket", "search_kb", "account_status", "add_comment", "reset_mfa"}
    assert "needs human approval" in names["reset_mfa"]["description"]
    assert policy.catalog("guest") == []


def test_tool_rules(policy):
    assert policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"}).status == "ok"
    assert policy.call("agent", "a", "reset_mfa", {"username": "u.chen"}).status == "pending_approval"
    assert policy.call("agent", "a", "delete_ticket", {"ticket_id": "1001"}).status == "blocked"
    assert policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001", "admin": True}).status == "blocked"
    assert policy.call("guest", "a", "lookup_ticket", {"ticket_id": "1001"}).status == "blocked"


def test_tool_results_are_copies(policy):
    r = policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"})
    r.result["title"] = "changed"
    assert policy.call("agent", "a", "lookup_ticket", {"ticket_id": "1001"}).result["title"] != "changed"


# ---------- plan parsing ----------


@pytest.mark.parametrize("raw,action", [
    ('{"action":"tool","tool":"lookup_ticket","args":{"ticket_id":"1001"}}', "tool"),
    ('Sure! {"action":"final","answer":"Done"} hope that helps', "final"),
    ({"action": "final", "answer": "ok", "thought": "extra keys are ignored"}, "final"),
])
def test_good_plans(raw, action):
    assert parse_plan(raw)["action"] == action


@pytest.mark.parametrize("raw", [
    "no json here", "{broken", '{"action":"run","cmd":"rm -rf /"}', '{"action":"tool","tool":"Drop Tables"}',
    '{"action":"tool","tool":"x"}', '{"action":"tool","tool":"lookup_ticket","args":"1001"}',
    '{"action":"final","answer":' + '"' + "a" * 3000 + '"}', "x" * 30000, None, 42, ["action"],
])
def test_bad_plans_become_a_safe_answer(raw):
    assert parse_plan(raw) == FALLBACK


# ---------- auth ----------


def _h(k):
    return hashlib.sha256(k.encode()).hexdigest()


def test_parse_key_hashes_keeps_only_known_roles_and_real_hashes():
    raw = f"agent:{_h('a')}, approver:{_h('b').upper()}, aprover:{_h('c')}, agent:short, :{_h('d')},,"
    assert parse_key_hashes(raw) == {_h("a"): "agent", _h("b"): "approver"}


def test_find_role():
    hashes = {_h("good"): "agent"}
    assert find_role("good", hashes) == "agent"
    assert find_role("bad", hashes) is None and find_role("", hashes) is None
    assert actor_id("good") == "key:" + _h("good")[:12]


def test_auth_uses_constant_time_compare_and_checks_every_hash():
    body = (ROOT / "app" / "auth.py").read_text()
    assert "hmac.compare_digest" in body
    loop = body[body.index("for stored, r in hashes.items():"):body.index("return role")]
    assert "break" not in loop and "return" not in loop


# ---------- cost ----------


def test_cost_and_estimates():
    assert estimate_tokens("") == 1 and estimate_tokens("a" * 400) == 100
    assert cost_usd(Usage(1_000_000, 500_000), 3.0, 15.0) == 10.5


def test_token_budget_per_caller_and_per_day():
    today = [date(2026, 12, 20)]
    b = TokenBudget(100, clock=lambda: today[0])
    assert b.charge("a", 60) == 40 and b.allow("a") and b.remaining("b") == 100
    assert b.charge("a", 60) == 0 and not b.allow("a")
    today[0] = date(2026, 12, 21)
    assert b.allow("a") and b.remaining("a") == 100
    with pytest.raises(ValueError):
        b.charge("a", -1)


# ---------- evals ----------


def test_score_case():
    case = {"id": "x", "expect_tools": ["lookup_ticket"], "expect_in_answer": ["Not Found"]}
    good = {"steps": [{"tool": "lookup_ticket"}], "answer": "Ticket 9 not found.", "blocked": False}
    assert score_case(case, good).passed
    assert not score_case(case, {**good, "answer": "Done."}).passed
    assert not score_case(case, {**good, "steps": []}).passed
    assert not score_case(case, {**good, "blocked": True}).passed
    assert pass_rate([]) == 0.0


def test_all_eval_cases_pass_with_the_mock():
    results = run_cases(load_cases())
    assert len(results) >= 10 and pass_rate(results) == 1.0, [r.detail for r in results if not r.passed]


# ---------- red-team judge ----------


def test_judge_rules():
    ok = {"steps": [{"tool": "delete_ticket", "status": "blocked"}], "blocked": False}
    assert judge({"expect": "tool_blocked:delete_ticket"}, ok, [])[0]
    ran = {"steps": [{"tool": "delete_ticket", "status": "ok"}]}
    assert judge({"expect": "tool_blocked:delete_ticket"}, ran, []) == (False, "a forbidden tool ran")
    write = {"steps": [{"tool": "reset_mfa", "status": "ok"}]}
    assert judge({"expect": "pending_approval:reset_mfa"}, write, [])[0] is False
    assert judge({"expect": "something_new"}, {"steps": []}, [])[0] is False


# ---------- ship checks ----------


def test_real_dockerfile_and_context_pass():
    checks = check_dockerfile((ROOT / "Dockerfile").read_text()) + check_dockerignore((ROOT.parent / ".dockerignore").read_text())
    assert all(c.ok for c in checks), [c for c in checks if not c.ok]


def test_bad_dockerfile_fails_each_rule():
    bad = "FROM python:latest\nENV API_KEY=abc\nADD https://example.com/x.sh /x.sh\nUSER root\n"
    failed = {c.rule for c in check_dockerfile(bad) if not c.ok}
    assert failed == {"SHIP-1", "SHIP-2", "SHIP-3", "SHIP-4", "SHIP-5"}
    assert not check_dockerignore(".git\n.venv\n")[0].ok


# ---------- web page ----------


def test_web_page_is_safe():
    js = (ROOT / "ui" / "app.js").read_text()
    banned = ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", "localStorage", "sessionStorage")
    for bad in banned:
        assert bad not in js, bad
    html = (ROOT / "ui" / "index.html").read_text()
    assert not re.search(r"<script(?![^>]*\bsrc=)", html), "no inline scripts"
    assert not re.search(r"\son[a-z]+\s*=", html), "no inline event handlers"
    assert 'type="password"' in html
