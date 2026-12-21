from agent_platform.findings import Finding
from agent_platform.report import run_all

LAB_MODULE = "compare"


def f(rule, status, subject="platform"):
    return Finding("a", rule, rule, status, "", subject)


def test_three_groups(lab):
    c = lab.compare([f("A", "fail"), f("B", "fail"), f("C", "pass")],
                    [f("B", "fail"), f("A", "pass"), f("D", "fail"), f("C", "fail")])
    assert c.fixed == ["platform:A"] and c.still_failing == ["platform:B"]
    assert c.new_failures == ["platform:C", "platform:D"] and c.regressed
    assert c.before == (1, 3) and c.after == (1, 4)


def test_same_rule_different_apps_are_different(lab):
    c = lab.compare([f("APP-3", "fail", "app-a")], [f("APP-3", "fail", "app-b")])
    assert c.fixed == ["app-a:APP-3"] and c.new_failures == ["app-b:APP-3"]


def test_accepted_risk_is_not_a_failure(lab):
    assert not lab.compare([f("ACR-3", "accepted")], [f("ACR-3", "accepted")]).regressed


def test_real_before_and_after(lab, examples):
    c = lab.compare(run_all(examples / "snapshot-before"), run_all(examples / "snapshot-platform"))
    assert c.fixed == ["helpdesk-agent:ROLE-4", "platform:LOG-2"] and not c.regressed
    assert c.before == (29, 31) and c.after == (31, 31)
