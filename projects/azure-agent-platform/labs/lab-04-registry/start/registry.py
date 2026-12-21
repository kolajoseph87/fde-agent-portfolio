"""Lab 04: check the container registry.

Fill in the TODO. The answer is in src/agent_platform/registry.py.
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result

AREA = "registry"


def check_registry(acr: dict[str, Any]) -> list[Finding]:
    """Return 3 findings:

    ACR-1 adminUserEnabled is exactly False                   (pass or fail)
    ACR-2 anonymousPullEnabled is not True                    (pass or fail)
    ACR-3 Registry is private:
          publicNetworkAccess == "Disabled"          -> pass
          else, sku name == "Basic"                  -> Finding(..., "accepted", ...)  Basic cannot be private (ADR 0002)
          else (Standard or Premium, still public)   -> fail: it could be private, so it must be
    """
    raise NotImplementedError("TODO: check_registry")
