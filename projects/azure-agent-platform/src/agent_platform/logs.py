"""Checks for logging: the Log Analytics workspace and Key Vault audit logs.

Input is the JSON from:
    az monitor log-analytics workspace show -g <rg> -n <workspace>
    az monitor diagnostic-settings list --resource <vault id>
"""

from __future__ import annotations

from typing import Any

from agent_platform.findings import Finding, result

AREA = "logs"
MIN_RETENTION_DAYS = 30
AUDIT_GROUPS = {"audit", "alllogs"}


def check_workspace(law: dict[str, Any]) -> list[Finding]:
    days = law.get("retentionInDays")
    ok = isinstance(days, int) and days >= MIN_RETENTION_DAYS
    return [result(AREA, "LOG-1", f"Logs are kept at least {MIN_RETENTION_DAYS} days", ok, f"retentionInDays={days}")]


def check_vault_audit(settings: Any) -> list[Finding]:
    """Older az versions return {"value": [...]}, newer ones return a list."""
    items = settings.get("value", []) if isinstance(settings, dict) else settings or []
    sends_audit = False
    for s in items:
        if not isinstance(s, dict) or not s.get("workspaceId"):
            continue
        for log in s.get("logs") or []:
            group = str(log.get("categoryGroup") or "").lower()
            if log.get("enabled") and (group in AUDIT_GROUPS or log.get("category") == "AuditEvent"):
                sends_audit = True
    return [result(AREA, "LOG-2", "Key Vault audit logs go to Log Analytics", sends_audit,
                   "audit logs on" if sends_audit else "no audit diagnostic setting")]
