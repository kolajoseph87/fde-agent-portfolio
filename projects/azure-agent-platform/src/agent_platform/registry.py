"""Checks for the container registry.

Input is the JSON from:
    az acr show -n <registry>
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result

AREA = "registry"


def check_registry(acr: dict[str, Any]) -> list[Finding]:
    sku = str((acr.get("sku") or {}).get("name", ""))
    public = str(acr.get("publicNetworkAccess", "Enabled"))
    out = [
        result(AREA, "ACR-1", "Admin user (shared password) is off", acr.get("adminUserEnabled") is False,
               f"adminUserEnabled={acr.get('adminUserEnabled')}"),
        result(AREA, "ACR-2", "Anonymous pull is off", acr.get("anonymousPullEnabled") is not True,
               f"anonymousPullEnabled={acr.get('anonymousPullEnabled')}"),
    ]
    if public == "Disabled":
        out.append(result(AREA, "ACR-3", "Registry is private", True, "public network access disabled"))
    elif sku == "Basic":
        # Basic cannot be private. Written down as an accepted risk in docs/adr/0002.
        out.append(Finding(AREA, "ACR-3", "Registry is private", "accepted",
                           "Basic tier has a public endpoint; Entra sign-in only (ADR 0002)"))
    else:
        out.append(result(AREA, "ACR-3", "Registry is private", False,
                          f"{sku} tier can be private: turn public network access off"))
    return out
