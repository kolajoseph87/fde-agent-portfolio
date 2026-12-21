"""Least-privilege checks for one app's managed identity.

Input is the JSON from:
    az role assignment list --all --query "[?principalId=='<app identity principal id>']"
"""

from __future__ import annotations

import re
from typing import Any

from agent_platform.findings import Finding, result

AREA = "roles"

# Deny by default: an app identity may hold ONLY these roles.
ALLOWED_ROLES = {"AcrPull", "Key Vault Secrets User", "Cognitive Services OpenAI User"}

# Roles that let an app change things or give itself more access. Always wrong for an app.
BROAD_ROLES = {
    "Owner", "Contributor", "User Access Administrator", "Role Based Access Control Administrator",
    "Key Vault Administrator", "Key Vault Secrets Officer", "AcrPush", "AcrDelete",
}

_WIDE_SCOPE = re.compile(r"^/subscriptions/[^/]+(/resourceGroups/[^/]+)?/?$", re.IGNORECASE)


def check_app_roles(app: str, assignments: list[dict[str, Any]], vault_id: str, registry_id: str) -> list[Finding]:
    names = [str(a.get("roleDefinitionName", "")) for a in assignments]
    scopes = [str(a.get("scope", "")) for a in assignments]

    broad = sorted({n for n in names if n in BROAD_ROLES})
    not_allowed = sorted({n for n in names if n not in ALLOWED_ROLES})
    wide = [s for s in scopes if _WIDE_SCOPE.match(s)]

    own_prefix = f"{vault_id}/secrets/{app}--".lower()
    secret_scopes = [str(a.get("scope", "")) for a in assignments if a.get("roleDefinitionName") == "Key Vault Secrets User"]
    bad_secret = [s for s in secret_scopes if not s.lower().startswith(own_prefix)]

    pull_scopes = [str(a.get("scope", "")) for a in assignments if a.get("roleDefinitionName") == "AcrPull"]
    bad_pull = [s for s in pull_scopes if s.lower() != registry_id.lower()]

    return [
        result(AREA, "ROLE-1", "No admin or write roles", not broad, ", ".join(broad) or "none", app),
        result(AREA, "ROLE-2", "Only allow-listed roles", not not_allowed, ", ".join(not_allowed) or "all allowed", app),
        result(AREA, "ROLE-3", "No role on a whole subscription or resource group", not wide,
               f"{len(wide)} wide scope(s)", app),
        result(AREA, "ROLE-4", "Reads only its own secrets (one role per secret)", not bad_secret,
               f"{len(bad_secret)} assignment(s) wider than its own secrets" if bad_secret
               else f"{len(secret_scopes)} secret(s)", app),
        result(AREA, "ROLE-5", "Pulls images only from the platform registry", bool(pull_scopes) and not bad_pull,
               "no AcrPull role" if not pull_scopes else f"{len(bad_pull)} other scope(s)", app),
    ]
