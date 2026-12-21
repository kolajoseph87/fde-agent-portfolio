"""Run every check on a snapshot folder made by scripts/platform-check.sh.

Snapshot folder:
    meta.json                  {"vault_id": ..., "registry_id": ..., "resource_group": ...}
    vnet.json                  az network vnet show
    environment.json           az containerapp env show
    registry.json              az acr show
    keyvault.json              az keyvault show
    keyvault-diagnostics.json  az monitor diagnostic-settings list
    keyvault-dns.json          az network private-dns record-set a list (zone privatelink.vaultcore.azure.net)
    workspace.json             az monitor log-analytics workspace show
    apps.json                  az containerapp list
    roles/<app>.json           az role assignment list (one file per app)

A missing or broken file is a FAIL: if we cannot see it, we cannot trust it.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from agent_platform.containerapp import check_app
from agent_platform.findings import Finding, result
from agent_platform.keyvault import check_keyvault
from agent_platform.logs import check_vault_audit, check_workspace
from agent_platform.names import SUBNET_PE, valid_app_name
from agent_platform.network import check_environment, check_vnet
from agent_platform.privatedns import check_vault_dns
from agent_platform.registry import check_registry
from agent_platform.roles import check_app_roles


def load(folder: Path, name: str) -> Any:
    """Read one JSON file. Returns None if it is missing, empty or not valid JSON."""
    path = folder / name
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def _missing(area: str, file: str) -> Finding:
    return result(area, "SNAP", f"Snapshot has {file}", False, "missing, empty or not valid JSON")


def run_all(folder: Path) -> list[Finding]:
    out: list[Finding] = []
    meta = load(folder, "meta.json") or {}
    vault_id = str(meta.get("vault_id", ""))
    registry_id = str(meta.get("registry_id", ""))

    single: list[tuple[str, str, Callable[[Any], list[Finding]], type]] = [
        ("network", "vnet.json", check_vnet, dict),
        ("network", "environment.json", check_environment, dict),
        ("registry", "registry.json", check_registry, dict),
        ("keyvault", "keyvault.json", check_keyvault, dict),
        ("logs", "workspace.json", check_workspace, dict),
        ("logs", "keyvault-diagnostics.json", check_vault_audit, object),
    ]
    for area, file, check, kind in single:
        data = load(folder, file)
        out.extend(check(data) if data is not None and isinstance(data, kind) else [_missing(area, file)])

    vnet = load(folder, "vnet.json")
    vault = load(folder, "keyvault.json")
    dns = load(folder, "keyvault-dns.json")
    if not isinstance(dns, list):
        out.append(_missing("network", "keyvault-dns.json"))
    elif isinstance(vnet, dict) and isinstance(vault, dict):  # if these are missing, that is already a FAIL above
        pe: dict[str, Any] = next((s for s in vnet.get("subnets") or [] if s.get("name") == SUBNET_PE), {})
        pe_prefix = str(pe.get("addressPrefix") or (pe.get("addressPrefixes") or [""])[0])
        out.extend(check_vault_dns(dns, str(vault.get("name", "")), pe_prefix))

    apps = load(folder, "apps.json")
    if not isinstance(apps, list):
        out.append(_missing("app", "apps.json"))
        return out
    for app in apps:
        if not isinstance(app, dict):
            continue
        name = str(app.get("name", ""))
        out.extend(check_app(app))
        roles = load(folder, f"roles/{name}.json") if valid_app_name(name) else None
        if isinstance(roles, list):
            out.extend(check_app_roles(name, roles, vault_id, registry_id))
        else:
            out.append(_missing("roles", f"roles/{name}.json"))
    return out


def score(findings: list[Finding]) -> tuple[int, int]:
    return sum(f.ok for f in findings), len(findings)


def render(findings: list[Finding]) -> str:
    labels = {"fail": "FAIL", "accepted": "RISK"}
    lines = [f"[{labels.get(f.status, 'PASS')}] {f.rule:<7} {f.subject:<16} {f.title} ({f.detail})" for f in findings]
    ok, total = score(findings)
    lines.append("")
    lines.append(f"{ok} of {total} checks OK. RISK means an accepted risk, written down in docs/adr.")
    return "\n".join(lines)


def save(findings: list[Finding], path: Path) -> None:
    path.write_text(json.dumps([f.to_dict() for f in findings], indent=2) + "\n", encoding="utf-8")


def read_saved(path: Path) -> list[Finding]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("a saved report must be a JSON list")
    return [Finding.from_dict(d) for d in data if isinstance(d, dict)]
