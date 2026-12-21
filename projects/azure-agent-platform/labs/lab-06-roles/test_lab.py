LAB_MODULE = "roles"


def ids(good):
    return good["meta"]["vault_id"], good["meta"]["registry_id"]


def test_good(lab, good, fails):
    v, r = ids(good)
    findings = lab.check_app_roles("helpdesk-agent", good["roles"], v, r)
    assert [f.rule for f in findings] == [f"ROLE-{i}" for i in range(1, 6)]
    assert fails(findings) == set() and all(f.subject == "helpdesk-agent" for f in findings)


def test_whole_vault_is_too_wide(lab, good, fails):
    v, r = ids(good)
    good["roles"][1]["scope"] = v
    assert fails(lab.check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-4"}


def test_prefix_trick(lab, good, fails):
    v, r = ids(good)
    assert "ROLE-4" in fails(lab.check_app_roles("helpdesk", good["roles"], v, r))


def test_owner_on_resource_group(lab, good, fails):
    v, r = ids(good)
    good["roles"].append({"roleDefinitionName": "Owner", "scope": v.split("/providers/")[0]})
    assert fails(lab.check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-1", "ROLE-2", "ROLE-3"}


def test_reader_on_subscription(lab, good, fails):
    v, r = ids(good)
    good["roles"].append({"roleDefinitionName": "Reader", "scope": "/subscriptions/00000000-0000-0000-0000-000000000000"})
    assert fails(lab.check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-2", "ROLE-3"}


def test_registry(lab, good, fails):
    v, r = ids(good)
    assert "ROLE-5" in fails(lab.check_app_roles("helpdesk-agent", good["roles"][1:], v, r))
    good["roles"][0]["scope"] = r.upper()
    assert fails(lab.check_app_roles("helpdesk-agent", good["roles"], v, r)) == set()
