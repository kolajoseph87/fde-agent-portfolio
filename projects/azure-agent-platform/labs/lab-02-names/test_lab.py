import pytest

LAB_MODULE = "names"


def test_suffix(lab):
    s = lab.platform_suffix("9E4A81B6-4583-44A2-A7E0-22F57450F36D")
    assert len(s) == 6 and s == lab.platform_suffix(" 9e4a81b6-4583-44a2-a7e0-22f57450f36d ")
    assert lab.platform_suffix("00000000-0000-0000-0000-000000000000") == "12b937"


def test_allow_list(lab):
    allowed = lab.PORTFOLIO_SUBSCRIPTION
    assert lab.is_allowed_subscription(allowed)
    for bad in (allowed + " ", allowed.upper(), allowed + "-prod", "my-work-sub", ""):
        assert not lab.is_allowed_subscription(bad)


@pytest.mark.parametrize("name,ok", [("helpdesk-agent", True), ("rag-1", True), ("ab", False), ("Help", False),
                                     ("help--desk", False), ("help-", False), ("a" * 25, False), ("x;rm", False)])
def test_app_names(lab, name, ok):
    assert lab.valid_app_name(name) is ok


def test_looks_secret(lab):
    assert lab.looks_secret("API_KEY_HASHES") and lab.looks_secret("db_password") and lab.looks_secret("SAS_TOKEN")
    assert not lab.looks_secret("APP_ENV") and not lab.looks_secret("LLM_PROVIDER")


def test_vault_secret_names(lab):
    assert lab.vault_secret_name("helpdesk-agent", "API_KEY_HASHES") == "helpdesk-agent--api-key-hashes"
    assert lab.vault_secret_name("helpdesk", "AGENT_XY") != lab.vault_secret_name("helpdesk-agent", "XY")
    with pytest.raises(ValueError):
        lab.vault_secret_name("bad--app", "XY")
