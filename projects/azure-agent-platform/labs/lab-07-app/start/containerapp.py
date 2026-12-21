"""Lab 07: check one container app.

Fill in the TODO. The answer is in src/agent_platform/containerapp.py.
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result
from agent_platform.names import looks_secret

AREA = "app"


def check_app(app: dict[str, Any]) -> list[Finding]:
    """Return 7 findings. Pass the app's name as the last argument of result().

    Where things are:
      app["properties"]["configuration"]["ingress"]       may be missing (no ingress is fine)
      app["properties"]["configuration"]["registries"]    list
      app["properties"]["configuration"]["secrets"]       list
      app["properties"]["template"]["scale"]["minReplicas"]   missing means 0
      app["properties"]["template"]["containers"][i]["env"]   list of {"name", "value"} or {"name", "secretRef"}
      app["identity"]["type"]

    APP-1 no ingress, or ingress.external is False
    APP-2 no ingress, or ingress.allowInsecure is not True
    APP-3 min replicas is 0
    APP-4 "UserAssigned" is in identity type
    APP-5 there is a registry, and every registry has "identity" and no "passwordSecretRef"
    APP-6 every secret has "keyVaultUrl"
    APP-7 no env var whose name looks_secret() has a plain "value"
    """
    raise NotImplementedError("TODO: check_app")
