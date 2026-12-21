"""Lab 05: check the shared Key Vault.

Fill in the TODO. The answer is in src/agent_platform/keyvault.py.
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result

AREA = "keyvault"


def check_keyvault(kv: dict[str, Any]) -> list[Finding]:
    """Return 5 findings, all from kv["properties"]:

    KV-1 enableRbacAuthorization is True
    KV-2 enablePurgeProtection is True
    KV-3 publicNetworkAccess == "Disabled"
    KV-4 networkAcls.defaultAction == "Deny" AND networkAcls.ipRules is empty (no IP left open)
    KV-5 at least one privateEndpointConnections item has privateLinkServiceConnectionState.status == "Approved"

    Careful: a missing setting is NOT safe. "is True" is safer than "truthy".
    """
    raise NotImplementedError("TODO: check_keyvault")
