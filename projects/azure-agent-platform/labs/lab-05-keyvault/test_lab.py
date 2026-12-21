import pytest

LAB_MODULE = "keyvault"


def test_good(lab, good, fails):
    findings = lab.check_keyvault(good["keyvault"])
    assert [f.rule for f in findings] == ["KV-1", "KV-2", "KV-3", "KV-4", "KV-5"] and fails(findings) == set()


@pytest.mark.parametrize("change,rule", [
    (lambda p: p.update(enableRbacAuthorization=False), "KV-1"),
    (lambda p: p.pop("enablePurgeProtection"), "KV-2"),
    (lambda p: p.update(publicNetworkAccess="Enabled"), "KV-3"),
    (lambda p: p["networkAcls"].update(ipRules=[{"value": "203.0.113.7/32"}]), "KV-4"),
    (lambda p: p["networkAcls"].update(defaultAction="Allow"), "KV-4"),
    (lambda p: p.update(privateEndpointConnections=[]), "KV-5"),
    (lambda p: p.update(privateEndpointConnections=[{"privateLinkServiceConnectionState": {"status": "Pending"}}]), "KV-5"),
])
def test_broken(lab, good, fails, change, rule):
    change(good["keyvault"]["properties"])
    assert fails(lab.check_keyvault(good["keyvault"])) == {rule}
