import pytest

LAB_MODULE = "plan"


@pytest.mark.parametrize("raw,action", [
    ('{"action":"tool","tool":"lookup_ticket","args":{"ticket_id":"1001"}}', "tool"),
    ('Sure! {"action":"final","answer":"Done"} hope that helps', "final"),
    ({"action": "final", "answer": "ok", "thought": "extra keys are ignored"}, "final"),
])
def test_good_plans(lab, raw, action):
    assert lab.parse_plan(raw)["action"] == action


def test_args_default_to_empty(lab):
    assert lab.parse_plan('{"action":"tool","tool":"search_kb"}')["args"] == {}


@pytest.mark.parametrize("raw", [
    "no json here", "{broken", '{"action":"run","cmd":"rm -rf /"}', '{"action":"tool","tool":"Drop Tables"}',
    '{"action":"tool","tool":"lookup_ticket","args":"1001"}', '{"action":"final","answer":"' + "a" * 3000 + '"}',
    "x" * 30000, None, 42, ["action"], '["action", "tool"]',
])
def test_bad_plans_become_a_safe_answer(lab, raw):
    assert lab.parse_plan(raw) == lab.FALLBACK


def test_fallback_is_a_copy(lab):
    lab.parse_plan("nope")["answer"] = "changed"
    assert lab.parse_plan("nope")["answer"] != "changed"
