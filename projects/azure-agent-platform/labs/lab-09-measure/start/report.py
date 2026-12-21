"""Lab 09: measure. Run every check on a snapshot folder.

Fill in every TODO. The answer is in src/agent_platform/report.py.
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
    """TODO: read folder/name as JSON.
    Return None if the file is missing (OSError), empty, or not valid JSON (json.JSONDecodeError).
    """
    raise NotImplementedError("TODO: load")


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

    # TODO: the apps.
    # 1. apps = load(folder, "apps.json"). If it is not a list: add _missing("app", "apps.json") and return out.
    # 2. For each app (a dict): add check_app(app).
    # 3. Load roles/<name>.json ONLY if valid_app_name(name) (never build a file path from untrusted text).
    #    If it is a list: add check_app_roles(name, roles, vault_id, registry_id).
    #    Otherwise: add _missing("roles", f"roles/{name}.json").
    raise NotImplementedError("TODO: run_all apps part")


def score(findings: list[Finding]) -> tuple[int, int]:
    """TODO: return (number of findings that are ok, total number of findings)."""
    raise NotImplementedError("TODO: score")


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
