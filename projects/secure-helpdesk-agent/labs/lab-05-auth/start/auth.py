"""LAB START FILE (lab 05), finished.
The answer to compare with is in app/auth.py.

API keys and roles.

- Only SHA-256 hashes of keys are stored (setting API_KEY_HASHES="role:hash,role:hash").
  A stolen setting does not reveal any key.
- Keys are compared in constant time, and every stored hash is always compared,
  so response time does not tell an attacker how close a guess was.
- Only known roles are accepted. A typo like "aprover" is dropped, not trusted.
"""

from __future__ import annotations

import hashlib
import hmac
import re

ROLES = frozenset({"agent", "approver"})
_HEX64 = re.compile(r"^[0-9a-f]{64}$")


def parse_key_hashes(raw: str) -> dict[str, str]:
    """"agent:<sha256>,approver:<sha256>" -> {sha256: role}. Bad items are skipped."""
    out: dict[str, str] = {}
    for item in filter(None, (p.strip() for p in raw.split(","))):
        role, _, digest = item.partition(":")
        digest = digest.strip().lower()
        if role.strip() in ROLES and _HEX64.fullmatch(digest):
            out[digest] = role.strip()
    return out


def digest_of(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def find_role(token: str, hashes: dict[str, str]) -> str | None:
    """Return the role for this key, or None. Compares against every stored hash."""
    if not token:
        return None
    digest = digest_of(token)
    role = None
    for stored, r in hashes.items():
        if hmac.compare_digest(stored, digest):
            role = r
    return role


def actor_id(token: str) -> str:
    """A stable, non-secret name for the caller in logs: the first 12 characters of the hash."""
    return f"key:{digest_of(token)[:12]}"
