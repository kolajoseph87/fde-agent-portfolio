LAB_MODULE = "registry"


def test_good_basic_registry(lab, good):
    assert {f.rule: f.status for f in lab.check_registry(good["registry"])} == {"ACR-1": "pass", "ACR-2": "pass", "ACR-3": "accepted"}


def test_admin_and_anonymous(lab, good, fails):
    good["registry"].update(adminUserEnabled=True, anonymousPullEnabled=True)
    assert fails(lab.check_registry(good["registry"])) == {"ACR-1", "ACR-2"}


def test_missing_admin_setting_fails(lab, good, fails):
    del good["registry"]["adminUserEnabled"]
    assert "ACR-1" in fails(lab.check_registry(good["registry"]))


def test_premium_must_be_private(lab, good, fails):
    good["registry"]["sku"] = {"name": "Premium"}
    assert fails(lab.check_registry(good["registry"])) == {"ACR-3"}
    good["registry"]["publicNetworkAccess"] = "Disabled"
    assert all(f.status == "pass" for f in lab.check_registry(good["registry"]))
