import pytest

LAB_MODULE = "containerapp"


def test_good(lab, good, fails):
    findings = lab.check_app(good["app"])
    assert [f.rule for f in findings] == [f"APP-{i}" for i in range(1, 8)]
    assert fails(findings) == set() and findings[0].subject == "helpdesk-agent"


@pytest.mark.parametrize("change,rule", [
    (lambda a: a["properties"]["configuration"]["ingress"].update(external=True), "APP-1"),
    (lambda a: a["properties"]["configuration"]["ingress"].update(allowInsecure=True), "APP-2"),
    (lambda a: a["properties"]["template"]["scale"].update(minReplicas=1), "APP-3"),
    (lambda a: a.update(identity={"type": "None"}), "APP-4"),
    (lambda a: a["properties"]["configuration"].update(registries=[{"server": "x", "username": "u", "passwordSecretRef": "p"}]), "APP-5"),
    (lambda a: a["properties"]["configuration"].update(registries=[]), "APP-5"),
    (lambda a: a["properties"]["configuration"].update(secrets=[{"name": "s"}]), "APP-6"),
    (lambda a: a["properties"]["template"]["containers"][0]["env"].append({"name": "DB_PASSWORD", "value": "x"}), "APP-7"),
])
def test_broken(lab, good, fails, change, rule):
    change(good["app"])
    assert fails(lab.check_app(good["app"])) == {rule}


def test_no_ingress_and_default_scale(lab, good, fails):
    del good["app"]["properties"]["configuration"]["ingress"]
    good["app"]["properties"]["template"]["scale"] = {}
    assert fails(lab.check_app(good["app"])) == set()
