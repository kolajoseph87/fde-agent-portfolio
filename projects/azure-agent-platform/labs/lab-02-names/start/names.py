"""Lab 02: fixed names and name rules.

Fill in every TODO. The answer is in src/agent_platform/names.py.
"""

from __future__ import annotations

import hashlib  # you need it for platform_suffix
import re

PORTFOLIO_SUBSCRIPTION = "fde-agent-portfolio"

APP_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,22}[a-z0-9]$")
ENV_VAR_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
SECRET_WORDS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "PASSWD", "HASH", "CONNECTION")


def platform_suffix(subscription_id: str) -> str:
    """6 characters, always the same for one subscription.

    TODO: strip spaces and make it lowercase, take the SHA-256 hex digest, keep the first 6 characters.
    """
    raise NotImplementedError("TODO: platform_suffix")


def registry_name(subscription_id: str) -> str:
    return f"acragentplat{platform_suffix(subscription_id)}"


def vault_name(subscription_id: str) -> str:
    return f"kv-agentplat-{platform_suffix(subscription_id)}"


def is_allowed_subscription(name: str) -> bool:
    """TODO: deny by default. Return True ONLY for the exact portfolio subscription name."""
    raise NotImplementedError("TODO: is_allowed_subscription")


def valid_app_name(name: str) -> bool:
    """TODO: True if APP_NAME_RE matches the whole name AND the name has no '--' in it."""
    raise NotImplementedError("TODO: valid_app_name")


def valid_env_var(name: str) -> bool:
    return bool(ENV_VAR_RE.fullmatch(name))


def looks_secret(env_var: str) -> bool:
    """TODO: True if any of SECRET_WORDS is inside env_var (ignore upper/lower case)."""
    raise NotImplementedError("TODO: looks_secret")


def secret_slug(env_var: str) -> str:
    """API_KEY_HASHES -> api-key-hashes. Raise ValueError if env_var is not valid."""
    if not valid_env_var(env_var):
        raise ValueError("invalid environment variable name")
    return env_var.lower().replace("_", "-")


def vault_secret_name(app: str, env_var: str) -> str:
    """helpdesk-agent + API_KEY_HASHES -> helpdesk-agent--api-key-hashes

    TODO: raise ValueError if the app name is not valid, then join app and slug with '--'.
    """
    raise NotImplementedError("TODO: vault_secret_name")


def identity_name(app: str) -> str:
    if not valid_app_name(app):
        raise ValueError("invalid app name")
    return f"id-{app}"
