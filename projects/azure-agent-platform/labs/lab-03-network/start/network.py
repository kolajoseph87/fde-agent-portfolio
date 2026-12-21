"""Lab 03: check the private network.

Fill in every TODO. The answer is in src/agent_platform/network.py.
"""

from __future__ import annotations

import ipaddress
from typing import Any

from agent_platform.findings import Finding, result
from agent_platform.names import SUBNET_APPS, SUBNET_PE

AREA = "network"
APPS_DELEGATION = "Microsoft.App/environments"


def _prefix(subnet: dict[str, Any]) -> str:
    """az returns either addressPrefix or a list in addressPrefixes."""
    p = subnet.get("addressPrefix")
    if not p:
        many = subnet.get("addressPrefixes") or []
        p = many[0] if many else ""
    return str(p)


def _network(cidr: str) -> ipaddress.IPv4Network | ipaddress.IPv6Network | None:
    try:
        return ipaddress.ip_network(cidr, strict=True)
    except ValueError:
        return None


def _delegations(subnet: dict[str, Any]) -> list[str]:
    return [str(d.get("serviceName", "")) for d in subnet.get("delegations") or []]


def check_vnet(vnet: dict[str, Any]) -> list[Finding]:
    """Return 5 findings: NET-1 to NET-5.

    NET-1 VNet uses private address ranges only   (hint: ipaddress network .is_private)
    NET-2 SUBNET_APPS exists and is /27 or bigger  (hint: .prefixlen <= 27)
    NET-3 SUBNET_APPS is delegated to APPS_DELEGATION (and nothing else)
    NET-4 SUBNET_PE exists, has a valid range, and is NOT delegated
    NET-5 every subnet is inside a VNet range (.subnet_of) and no two subnets overlap (.overlaps)

    Use result(AREA, "NET-1", "title", ok, "detail") for each one.
    """
    raise NotImplementedError("TODO: check_vnet")


def check_environment(env: dict[str, Any]) -> list[Finding]:
    """Return 3 findings from env["properties"]:

    NET-6 vnetConfiguration.internal is True  (exactly True: missing means NOT internal)
    NET-7 vnetConfiguration.infrastructureSubnetId is set
    NET-8 appLogsConfiguration.destination == "log-analytics"
    """
    raise NotImplementedError("TODO: check_environment")
