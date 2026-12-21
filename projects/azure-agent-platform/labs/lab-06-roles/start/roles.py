"""Lab 06: least privilege for one app identity.

Fill in the TODO. The answer is in src/agent_platform/roles.py.
"""

from __future__ import annotations

import re
from typing import Any

from agent_platform.findings import Finding, result

AREA = "roles"

ALLOWED_ROLES = {"AcrPull", "Key Vault Secrets User", "Cognitive Services OpenAI User"}
BROAD_ROLES = {
    "Owner", "Contributor", "User Access Administrator", "Role Based Access Control Administrator",
    "Key Vault Administrator", "Key Vault Secrets Officer", "AcrPush", "AcrDelete",
}

# Matches "/subscriptions/<id>" and "/subscriptions/<id>/resourceGroups/<name>" (scopes that are too wide)
_WIDE_SCOPE = re.compile(r"^/subscriptions/[^/]+(/resourceGroups/[^/]+)?/?$", re.IGNORECASE)


def check_app_roles(app: str, assignments: list[dict[str, Any]], vault_id: str, registry_id: str) -> list[Finding]:
    """Return 5 findings. Pass `app` as the last argument of result(), so the finding names the app.

    Each assignment has "roleDefinitionName" and "scope".

    ROLE-1 no role name is in BROAD_ROLES
    ROLE-2 every role name is in ALLOWED_ROLES (deny by default)
    ROLE-3 no scope matches _WIDE_SCOPE
    ROLE-4 every "Key Vault Secrets User" scope starts with  vault_id + "/secrets/" + app + "--"
    ROLE-5 there is at least one "AcrPull" and every AcrPull scope equals registry_id

    Compare IDs WITHOUT case (Azure is not consistent): use .lower() on both sides.
    """
    raise NotImplementedError("TODO: check_app_roles")
