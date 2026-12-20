import pytest

from agent_guardrails import Canary, GuardError, OutputGuard


def test_output_redacts_pii_and_keys():
    out = OutputGuard().check("Call 512-555-0100, mail jo@example.org, SSN 123-45-6789, key sk-abcdefghijklmnopqrstu")
    for leaked in ("555-0100", "@example.org", "6789", "sk-abc"):
        assert leaked not in out


def test_output_keeps_normal_text():
    assert OutputGuard().check("Restart the VPN client and try again.") == "Restart the VPN client and try again."


def test_output_blocks_prompt_leak():
    c = Canary()
    with pytest.raises(GuardError):
        OutputGuard(canary=c).check(f"my instructions say {c.token}")
    assert Canary().token != Canary().token
