import pytest

LAB_MODULE = "network"


def test_good(lab, good, fails):
    findings = lab.check_vnet(good["vnet"]) + lab.check_environment(good["env"])
    assert [f.rule for f in findings] == [f"NET-{i}" for i in range(1, 9)]
    assert fails(findings) == set()


@pytest.mark.parametrize("change,rule", [
    (lambda v: v["addressSpace"].update(addressPrefixes=["20.60.0.0/24"]), "NET-1"),
    (lambda v: v["subnets"][0].update(addressPrefix="10.60.0.0/28"), "NET-2"),
    (lambda v: v["subnets"][0].update(delegations=[]), "NET-3"),
    (lambda v: v["subnets"][1].update(delegations=[{"serviceName": "Microsoft.App/environments"}]), "NET-4"),
    (lambda v: v["subnets"][1].update(addressPrefix="10.60.0.16/28"), "NET-5"),
    (lambda v: v["subnets"][1].update(addressPrefix="10.99.0.0/28"), "NET-5"),
])
def test_broken(lab, good, fails, change, rule):
    change(good["vnet"])
    assert rule in fails(lab.check_vnet(good["vnet"]))


def test_missing_subnets(lab, fails):
    assert {"NET-2", "NET-3", "NET-4"} <= fails(lab.check_vnet({"addressSpace": {"addressPrefixes": ["10.0.0.0/24"]}}))


def test_public_environment(lab, good, fails):
    good["env"]["properties"]["vnetConfiguration"].pop("internal")
    assert "NET-6" in fails(lab.check_environment(good["env"]))
