"""Tests for the bash scripts and the course text.

1. The bash rules in scripts/lib.sh give the same answers as the Python rules.
2. Static rules: dangerous settings never appear in the scripts.
3. Course rule: no "#" comments inside copy-and-paste command blocks (zsh on macOS breaks on them).
"""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from agent_platform import names

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
LIB = SCRIPTS / "lib.sh"
RUNNABLE = sorted([*(p for p in SCRIPTS.glob("*.sh") if p.name != "lib.sh"), *ROOT.glob("apps/*/*.sh")])
BASH = shutil.which("bash")

needs_bash = pytest.mark.skipif(BASH is None, reason="bash not installed")


def bash(code: str) -> subprocess.CompletedProcess[str]:
    assert BASH is not None
    return subprocess.run([BASH, "-c", f'source "{LIB}"; {code}'], capture_output=True, text=True, timeout=30, check=False)


@needs_bash
@pytest.mark.parametrize("sub", ["00000000-0000-0000-0000-000000000000", "9E4A81B6-4583-44A2-A7E0-22F57450F36D", "abc"])
def test_suffix_same_in_bash_and_python(sub):
    assert bash(f'platform_suffix "{sub}"').stdout.strip() == names.platform_suffix(sub)


@needs_bash
@pytest.mark.parametrize("app", ["helpdesk-agent", "abc", "ab", "Help", "help--desk", "help-", "a" * 25, "x;y", "rag-1"])
def test_app_name_rule_same(app):
    assert (bash(f"valid_app_name '{app}'").returncode == 0) is names.valid_app_name(app)


@needs_bash
@pytest.mark.parametrize("var", ["API_KEY_HASHES", "APP_ENV", "DB_PASSWORD", "LLM_PROVIDER", "SAS_TOKEN"])
def test_secret_rules_same(var):
    assert bash(f"secret_slug {var}").stdout == names.secret_slug(var)
    assert (bash(f"looks_secret {var}").returncode == 0) is names.looks_secret(var)


@needs_bash
def test_fixed_names_same():
    fields = "$RG $VNET $VNET_RANGE $SUBNET_APPS $SUBNET_APPS_RANGE $SUBNET_PE $SUBNET_PE_RANGE $ENV_NAME $LAW $PORTFOLIO_SUBSCRIPTION"
    out = bash(f'echo "{fields}"')
    assert out.stdout.split() == [
        names.RESOURCE_GROUP, names.VNET, names.VNET_RANGE, names.SUBNET_APPS, names.SUBNET_APPS_RANGE,
        names.SUBNET_PE, names.SUBNET_PE_RANGE, names.ENVIRONMENT, names.WORKSPACE, names.PORTFOLIO_SUBSCRIPTION,
    ]


@needs_bash
def test_wrong_subscription_is_refused(tmp_path):
    fake = tmp_path / "az"
    fake.write_text('#!/usr/bin/env bash\necho "my-work-subscription"\n')
    fake.chmod(0o755)
    r = subprocess.run([BASH, "-c", f'PATH="{tmp_path}:$PATH"; source "{LIB}"; use_portfolio_subscription; echo REACHED'],
                       capture_output=True, text=True, timeout=30, check=False)
    assert r.returncode != 0 and "REACHED" not in r.stdout and "only runs in" in r.stderr


def text(p: Path) -> str:
    return p.read_text(encoding="utf-8")


@pytest.mark.parametrize("script", RUNNABLE, ids=lambda p: p.name)
def test_scripts_are_strict(script):
    body = text(script)
    assert body.startswith("#!/usr/bin/env bash\n")
    assert "\nset -euo pipefail\n" in body
    assert "set -x" not in body, "set -x prints secrets"


ALL_SCRIPTS = "\n".join(text(p) for p in SCRIPTS.glob("*.sh"))


@pytest.mark.parametrize("bad", [
    "--ingress external", "--internal-only false", "--admin-enabled true", "--allow-insecure true",
    "--enable-purge-protection false", "--enable-rbac-authorization false", "--default-action Allow",
    "--role Owner", "--role Contributor",
])
def test_dangerous_settings_never_used(bad):
    assert bad not in ALL_SCRIPTS


def test_secrets_never_on_the_command_line():
    """az keyvault secret set must read from a file, never --value (it would show in 'ps')."""
    for line in ALL_SCRIPTS.splitlines():
        if "keyvault secret set" in line:
            assert "--file" in line and "--value" not in line


def test_vault_opens_only_in_the_helper():
    opens = [p.name for p in SCRIPTS.glob("*.sh") if "--public-network-access Enabled" in text(p)]
    assert opens == ["lib.sh"]
    for p in SCRIPTS.glob("*.sh"):
        if "kv_open_for_me" in text(p) and p.name != "lib.sh":
            assert re.search(r"trap .*(kv_close|cleanup)", text(p)), f"{p.name} opens the vault without a trap"


def test_min_replicas_one_only_in_the_test_helper():
    users = sorted(p.name for p in SCRIPTS.glob("*.sh") if "--min-replicas 1" in text(p))
    assert users == ["app-test.sh"]
    assert re.search(r"cleanup\(\) \{ kv_close; turn_off; \}", text(SCRIPTS / "app-test.sh"))
    assert "trap cleanup EXIT INT TERM" in text(SCRIPTS / "app-test.sh")


def test_platform_up_proves_the_vault_dns_record():
    body = text(SCRIPTS / "platform-up.sh")
    assert "dns-zone-group list" in body and "record-set a show" in body
    assert "dns-zone-group show" not in body, "show can say OK when the zone group is missing"


def test_keys_are_never_printed():
    """Stored keys go to Key Vault and the clipboard only. Nothing may echo a key value."""
    wrapper = text(ROOT / "apps" / "helpdesk-agent" / "deploy.sh")
    assert "_KEY\"" not in wrapper and "shown ONCE" not in wrapper
    lib = text(LIB)
    body = lib[lib.index("copy_key_to_clipboard() {"):]
    body = body[:body.index("\n}\n")]
    assert "| clipboard_copy" in body
    assert not re.search(r"(echo|info|say|printf '%s\\n') .*\$value", body)
    for p in SCRIPTS.glob("*.sh"):
        if "copy_key_to_clipboard" in text(p) and p.name != "lib.sh":
            assert re.search(r"trap .*(kv_close|cleanup)", text(p)), p.name


def test_secret_references_are_versioned():
    body = text(SCRIPTS / "app-deploy.sh")
    assert 'keyvaultref:$secret_uri' in body and "--query id -o tsv" in body
    assert "SECRETS_UPDATED_AT" in body


def test_build_context_option_is_safe():
    body = text(SCRIPTS / "app-deploy.sh")
    assert '-f "$DOCKERFILE" "$CONTEXT"' in body
    assert '"$DOCKERFILE" != *..*' in body, "the Dockerfile path must stay inside the context"


def test_retry_messages_go_to_stderr():
    """retry runs inside $(...) to read a key: its messages must not end up in the value."""
    assert 'trying again in 15 seconds ($n of 7)..." >&2' in text(LIB)


def test_every_runnable_script_checks_the_subscription():
    for p in RUNNABLE:
        assert "use_portfolio_subscription" in text(p), p.name


DOCS = sorted([*ROOT.glob("*.md"), *(ROOT / "course").glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / "labs").rglob("*.md")])
BLOCK = re.compile(r"```(?:bash|sh|zsh)\n(.*?)```", re.S)


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_comments_in_command_blocks(doc):
    for block in BLOCK.findall(text(doc)):
        for line in block.splitlines():
            assert not re.match(r"^\s*#", line) and " #" not in line, f"comment in a command block: {line!r}"
