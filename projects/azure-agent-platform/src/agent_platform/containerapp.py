"""Checks for one container app.

Input is one item from:
    az containerapp list -g <rg>
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result
from agent_platform.names import looks_secret

AREA = "app"


def check_app(app: dict[str, Any]) -> list[Finding]:
    name = str(app.get("name", "?"))
    props = app.get("properties") or {}
    config = props.get("configuration") or {}
    ingress = config.get("ingress")
    template = props.get("template") or {}
    scale = template.get("scale") or {}
    identity = app.get("identity") or {}
    registries = config.get("registries") or []
    secrets = config.get("secrets") or []

    plain_secret_vars = sorted(
        str(e.get("name"))
        for c in template.get("containers") or []
        for e in c.get("env") or []
        if looks_secret(str(e.get("name", ""))) and "value" in e and not e.get("secretRef")
    )
    min_replicas = scale.get("minReplicas") or 0  # not set means 0

    return [
        result(AREA, "APP-1", "Ingress is internal only", ingress is None or ingress.get("external") is False,
               "no ingress" if ingress is None else f"external={ingress.get('external')}", name),
        result(AREA, "APP-2", "Plain HTTP is refused", ingress is None or ingress.get("allowInsecure") is not True,
               "no ingress" if ingress is None else f"allowInsecure={ingress.get('allowInsecure')}", name),
        result(AREA, "APP-3", "Scales to zero when idle (min replicas 0)", min_replicas == 0,
               f"minReplicas={min_replicas}", name),
        result(AREA, "APP-4", "Runs as its own user-assigned identity", "UserAssigned" in str(identity.get("type", "")),
               f"identity type={identity.get('type')}", name),
        result(AREA, "APP-5", "Pulls images with its identity, not a password",
               bool(registries) and all(r.get("identity") and not r.get("passwordSecretRef") for r in registries),
               f"{len(registries)} registry setting(s)", name),
        result(AREA, "APP-6", "Every secret is a Key Vault reference", all(s.get("keyVaultUrl") for s in secrets),
               f"{len(secrets)} secret(s)", name),
        result(AREA, "APP-7", "No secret sits in a plain environment variable", not plain_secret_vars,
               ", ".join(plain_secret_vars) or "none", name),
    ]
