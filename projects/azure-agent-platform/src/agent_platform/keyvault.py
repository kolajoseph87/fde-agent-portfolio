"""Checks for the shared Key Vault.

Input is the JSON from:
    az keyvault show -n <vault>
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result

AREA = "keyvault"


def check_keyvault(kv: dict[str, Any]) -> list[Finding]:
    p = kv.get("properties") or {}
    acls = p.get("networkAcls") or {}
    ip_rules = [str(r.get("value", "")) for r in acls.get("ipRules") or []]
    approved = [
        c for c in p.get("privateEndpointConnections") or []
        if ((c.get("privateLinkServiceConnectionState") or {}).get("status")) == "Approved"
    ]
    return [
        result(AREA, "KV-1", "Access uses Azure RBAC (not access policies)", p.get("enableRbacAuthorization") is True,
               f"enableRbacAuthorization={p.get('enableRbacAuthorization')}"),
        result(AREA, "KV-2", "Purge protection is on", p.get("enablePurgeProtection") is True,
               f"enablePurgeProtection={p.get('enablePurgeProtection')}"),
        result(AREA, "KV-3", "Public network access is off", p.get("publicNetworkAccess") == "Disabled",
               f"publicNetworkAccess={p.get('publicNetworkAccess')}"),
        result(AREA, "KV-4", "Firewall denies by default and has no IP left open",
               acls.get("defaultAction") == "Deny" and not ip_rules,
               f"defaultAction={acls.get('defaultAction')}, open IPs={len(ip_rules)}"),
        result(AREA, "KV-5", "Reached through an approved private endpoint", bool(approved),
               f"{len(approved)} approved private endpoint(s)"),
    ]
