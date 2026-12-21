"""Every rule: the good platform passes, and one broken setting makes exactly that rule fail."""

import pytest

from agent_platform import names
from agent_platform.containerapp import check_app
from agent_platform.keyvault import check_keyvault
from agent_platform.logs import check_vault_audit, check_workspace
from agent_platform.network import check_environment, check_vnet
from agent_platform.privatedns import check_vault_dns
from agent_platform.registry import check_registry
from agent_platform.roles import check_app_roles

# ---------- names ----------


def test_suffix_is_stable_and_short():
    a = names.platform_suffix("ABC-123")
    assert a == names.platform_suffix(" abc-123 ") and len(a) == 6
    assert names.platform_suffix("other") != a
    assert len(names.vault_name("x")) <= 24


@pytest.mark.parametrize("name,ok", [
    ("fde-agent-portfolio", True), ("FDE-agent-portfolio", False), ("fde-agent-portfolio-prod", False), ("", False),
])
def test_subscription_allow_list(name, ok):
    assert names.is_allowed_subscription(name) is ok


@pytest.mark.parametrize("name,ok", [
    ("helpdesk-agent", True), ("abc", True), ("ab", False), ("Helpdesk", False), ("help--desk", False),
    ("-help", False), ("help-", False), ("a" * 25, False), ("help desk", False), ("help;rm", False),
])
def test_app_names(name, ok):
    assert names.valid_app_name(name) is ok


def test_secret_names_cannot_collide_between_apps():
    # app "helpdesk" + AGENT_XY and app "helpdesk-agent" + XY must not give the same vault name
    assert names.vault_secret_name("helpdesk", "AGENT_XY") != names.vault_secret_name("helpdesk-agent", "XY")
    assert names.vault_secret_name("helpdesk-agent", "API_KEY_HASHES") == "helpdesk-agent--api-key-hashes"
    with pytest.raises(ValueError):
        names.vault_secret_name("bad--app", "X_Y")
    with pytest.raises(ValueError):
        names.secret_slug("lower")


def test_looks_secret():
    assert names.looks_secret("API_KEY_HASHES") and names.looks_secret("db_password")
    assert not names.looks_secret("APP_ENV")


# ---------- network ----------


def test_good_network(good, fails):
    assert fails(check_vnet(good["vnet"]) + check_environment(good["env"])) == set()


@pytest.mark.parametrize("change,rule", [
    (lambda v: v["addressSpace"].update(addressPrefixes=["20.60.0.0/24"]), "NET-1"),
    (lambda v: v["subnets"][0].update(addressPrefix="10.60.0.0/28"), "NET-2"),
    (lambda v: v["subnets"][0].update(delegations=[]), "NET-3"),
    (lambda v: v["subnets"][1].update(delegations=[{"serviceName": "Microsoft.App/environments"}]), "NET-4"),
    (lambda v: v["subnets"][1].update(addressPrefix="10.60.0.16/28"), "NET-5"),
    (lambda v: v["subnets"][1].update(addressPrefix="10.99.0.0/28"), "NET-5"),
])
def test_broken_network(good, fails, change, rule):
    change(good["vnet"])
    assert rule in fails(check_vnet(good["vnet"]))


def test_missing_subnets_fail(fails):
    assert {"NET-2", "NET-3", "NET-4"} <= fails(check_vnet({"addressSpace": {"addressPrefixes": ["10.0.0.0/24"]}}))


def test_address_prefixes_list_form(good, fails):
    s = good["vnet"]["subnets"][0]
    s["addressPrefixes"] = [s.pop("addressPrefix")]
    assert fails(check_vnet(good["vnet"])) == set()


def test_public_environment_fails(good, fails):
    good["env"]["properties"]["vnetConfiguration"]["internal"] = False
    good["env"]["properties"]["appLogsConfiguration"] = {}
    assert {"NET-6", "NET-8"} <= fails(check_environment(good["env"]))


# ---------- registry ----------


def test_good_registry(good):
    f = {x.rule: x.status for x in check_registry(good["registry"])}
    assert f == {"ACR-1": "pass", "ACR-2": "pass", "ACR-3": "accepted"}


def test_broken_registry(good, fails):
    good["registry"].update(adminUserEnabled=True, anonymousPullEnabled=True, sku={"name": "Premium"})
    assert fails(check_registry(good["registry"])) == {"ACR-1", "ACR-2", "ACR-3"}


def test_private_registry_passes(good):
    good["registry"]["publicNetworkAccess"] = "Disabled"
    assert all(x.status == "pass" for x in check_registry(good["registry"]))


# ---------- key vault ----------


def test_good_vault(good, fails):
    assert fails(check_keyvault(good["keyvault"])) == set()


@pytest.mark.parametrize("change,rule", [
    (lambda p: p.update(enableRbacAuthorization=False), "KV-1"),
    (lambda p: p.update(enablePurgeProtection=None), "KV-2"),
    (lambda p: p.update(publicNetworkAccess="Enabled"), "KV-3"),
    (lambda p: p["networkAcls"].update(ipRules=[{"value": "203.0.113.7/32"}]), "KV-4"),
    (lambda p: p["networkAcls"].update(defaultAction="Allow"), "KV-4"),
    (lambda p: p.update(privateEndpointConnections=[{"privateLinkServiceConnectionState": {"status": "Pending"}}]), "KV-5"),
])
def test_broken_vault(good, fails, change, rule):
    change(good["keyvault"]["properties"])
    assert fails(check_keyvault(good["keyvault"])) == {rule}


# ---------- logs ----------


def test_logs(good, fails):
    assert fails(check_workspace(good["workspace"]) + check_vault_audit(good["diagnostics"])) == set()
    assert fails(check_workspace({"retentionInDays": 7})) == {"LOG-1"}
    assert fails(check_vault_audit([])) == {"LOG-2"}
    assert fails(check_vault_audit({"value": good["diagnostics"]})) == set()
    assert fails(check_vault_audit([{"workspaceId": "", "logs": [{"categoryGroup": "audit", "enabled": True}]}])) == {"LOG-2"}


# ---------- container app ----------


def test_good_app(good, fails):
    assert fails(check_app(good["app"])) == set()


@pytest.mark.parametrize("change,rule", [
    (lambda a: a["properties"]["configuration"]["ingress"].update(external=True), "APP-1"),
    (lambda a: a["properties"]["configuration"]["ingress"].update(allowInsecure=True), "APP-2"),
    (lambda a: a["properties"]["template"]["scale"].update(minReplicas=1), "APP-3"),
    (lambda a: a.update(identity={"type": "SystemAssigned"}), "APP-4"),
    (lambda a: a["properties"]["configuration"].update(registries=[{"server": "x", "username": "u", "passwordSecretRef": "p"}]), "APP-5"),
    (lambda a: a["properties"]["configuration"].update(secrets=[{"name": "s"}]), "APP-6"),
    (lambda a: a["properties"]["template"]["containers"][0]["env"].append({"name": "OPENAI_API_KEY", "value": "sk-x"}), "APP-7"),
])
def test_broken_app(good, fails, change, rule):
    change(good["app"])
    assert fails(check_app(good["app"])) == {rule}


def test_no_ingress_is_fine_and_unset_min_is_zero(good, fails):
    del good["app"]["properties"]["configuration"]["ingress"]
    good["app"]["properties"]["template"]["scale"] = {}
    assert fails(check_app(good["app"])) == set()


# ---------- roles ----------


def _roles(good):
    return good["meta"]["vault_id"], good["meta"]["registry_id"]


def test_good_roles(good, fails):
    v, r = _roles(good)
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == set()


def test_vault_wide_secret_role_fails(good, fails):
    v, r = _roles(good)
    good["roles"][1]["scope"] = v
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-4"}


def test_other_apps_secret_fails(good, fails):
    v, r = _roles(good)
    good["roles"][1]["scope"] = f"{v}/secrets/billing-agent--db-password"
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-4"}


def test_prefix_trick_fails(good, fails):
    """App 'helpdesk' must not read secrets of app 'helpdesk-agent'."""
    v, r = _roles(good)
    assert "ROLE-4" in fails(check_app_roles("helpdesk", good["roles"], v, r))


def test_owner_on_resource_group_fails(good, fails):
    v, r = _roles(good)
    rg = v.split("/providers/")[0]
    good["roles"].append({"roleDefinitionName": "Owner", "scope": rg})
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-1", "ROLE-2", "ROLE-3"}


def test_subscription_scope_and_unknown_role_fail(good, fails):
    v, r = _roles(good)
    good["roles"].append({"roleDefinitionName": "Reader", "scope": "/subscriptions/00000000-0000-0000-0000-000000000000"})
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-2", "ROLE-3"}


def test_pull_from_other_registry_fails(good, fails):
    v, r = _roles(good)
    good["roles"][0]["scope"] = r.replace("acragentplat", "acrother")
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == {"ROLE-5"}
    assert "ROLE-5" in fails(check_app_roles("helpdesk-agent", good["roles"][1:], v, r))


def test_ids_compared_without_case(good, fails):
    v, r = _roles(good)
    for a in good["roles"]:
        a["scope"] = a["scope"].upper()
    assert fails(check_app_roles("helpdesk-agent", good["roles"], v, r)) == set()


# ---------- private DNS ----------


def test_vault_dns():
    good = [{"name": "kv-a", "aRecords": [{"ipv4Address": "10.60.0.36"}]}]
    assert check_vault_dns(good, "KV-A", "10.60.0.32/28")[0].ok
    assert not check_vault_dns([], "kv-a", "10.60.0.32/28")[0].ok
    assert not check_vault_dns([{"name": "kv-b", "aRecords": [{"ipv4Address": "10.60.0.36"}]}], "kv-a", "10.60.0.32/28")[0].ok
    assert not check_vault_dns([{"name": "kv-a", "aRecords": [{"ipv4Address": "20.1.2.3"}]}], "kv-a", "10.60.0.32/28")[0].ok
    assert not check_vault_dns(good, "", "10.60.0.32/28")[0].ok
    assert not check_vault_dns(good, "kv-a", "not-a-range")[0].ok
