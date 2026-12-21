"""Check that the Key Vault name resolves to its private endpoint inside the VNet.

Without this DNS record, apps cannot find the vault at all (the vault's public access is off),
and Container Apps fails with "Unable to get value using Managed identity".

Input is the JSON from:
    az network private-dns record-set a list -g <rg> -z privatelink.vaultcore.azure.net
"""

from __future__ import annotations

import ipaddress
from typing import Any

from agent_platform.findings import Finding, result

AREA = "network"


def check_vault_dns(records: list[dict[str, Any]], vault_name: str, pe_prefix: str) -> list[Finding]:
    ips = [
        str(a.get("ipv4Address", ""))
        for r in records
        if str(r.get("name", "")).lower() == vault_name.lower()
        for a in r.get("aRecords") or []
    ]
    try:
        subnet = ipaddress.ip_network(pe_prefix, strict=True)
    except ValueError:
        subnet = None
    inside = []
    for ip in ips:
        try:
            if subnet is not None and ipaddress.ip_address(ip) in subnet:
                inside.append(ip)
        except ValueError:
            continue
    ok = bool(vault_name) and bool(ips) and len(inside) == len(ips)
    detail = ", ".join(ips) if ips else f"no private DNS record for '{vault_name}'"
    return [result(AREA, "NET-9", "Key Vault name points to its private endpoint", ok, detail)]
