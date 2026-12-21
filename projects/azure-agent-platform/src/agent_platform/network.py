"""Checks for the private network and the Container Apps environment.

Input is the JSON from:
    az network vnet show -g <rg> -n <vnet>
    az containerapp env show -g <rg> -n <env>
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
    out: list[Finding] = []
    ranges = [_network(str(p)) for p in (vnet.get("addressSpace") or {}).get("addressPrefixes") or []]
    good_ranges = [r for r in ranges if r is not None]
    out.append(
        result(
            AREA, "NET-1", "VNet uses private address ranges only",
            bool(ranges) and len(good_ranges) == len(ranges) and all(r.is_private for r in good_ranges),
            ", ".join(str(r) for r in good_ranges) or "no address range",
        )
    )

    subnets = {str(s.get("name")): s for s in vnet.get("subnets") or []}
    apps = subnets.get(SUBNET_APPS)
    apps_net = _network(_prefix(apps)) if apps else None
    out.append(
        result(
            AREA, "NET-2", f"'{SUBNET_APPS}' subnet is /27 or bigger",
            apps_net is not None and apps_net.prefixlen <= 27,
            str(apps_net) if apps_net else f"subnet '{SUBNET_APPS}' not found",
        )
    )
    out.append(
        result(
            AREA, "NET-3", f"'{SUBNET_APPS}' subnet is delegated to Container Apps",
            apps is not None and _delegations(apps) == [APPS_DELEGATION],
            ", ".join(_delegations(apps)) if apps else "missing",
        )
    )

    pe = subnets.get(SUBNET_PE)
    out.append(
        result(
            AREA, "NET-4", f"'{SUBNET_PE}' subnet exists and is not delegated",
            pe is not None and not _delegations(pe) and _network(_prefix(pe)) is not None,
            _prefix(pe) if pe else f"subnet '{SUBNET_PE}' not found",
        )
    )

    nets = [n for n in (_network(_prefix(s)) for s in subnets.values()) if n is not None]
    inside = all(any(n.version == r.version and n.subnet_of(r) for r in good_ranges) for n in nets)  # type: ignore[arg-type]
    overlap = any(a.overlaps(b) for i, a in enumerate(nets) for b in nets[i + 1:])
    out.append(
        result(
            AREA, "NET-5", "Subnets sit inside the VNet and do not overlap",
            bool(nets) and inside and not overlap,
            "overlap found" if overlap else ("a subnet is outside the VNet range" if not inside else f"{len(nets)} subnets"),
        )
    )
    return out


def check_environment(env: dict[str, Any]) -> list[Finding]:
    props = env.get("properties") or {}
    vnet_cfg = props.get("vnetConfiguration") or {}
    logs = props.get("appLogsConfiguration") or {}
    return [
        result(
            AREA, "NET-6", "Container Apps environment is internal only (no public IP)",
            vnet_cfg.get("internal") is True,
            f"internal={vnet_cfg.get('internal')}",
        ),
        result(
            AREA, "NET-7", "Container Apps environment is inside our VNet",
            bool(vnet_cfg.get("infrastructureSubnetId")),
            "subnet set" if vnet_cfg.get("infrastructureSubnetId") else "no VNet subnet",
        ),
        result(
            AREA, "NET-8", "Container Apps environment sends logs to Log Analytics",
            logs.get("destination") == "log-analytics",
            f"destination={logs.get('destination')}",
        ),
    ]
