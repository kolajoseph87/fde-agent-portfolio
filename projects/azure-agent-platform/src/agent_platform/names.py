"""Fixed names for the shared platform, and the rules for app and secret names.

The bash scripts (scripts/lib.sh) use the same rules. A test checks that both agree.
"""

from __future__ import annotations

import hashlib
import re

# Allow-list: the ONLY subscription the scripts may touch. Deny everything else.
PORTFOLIO_SUBSCRIPTION = "fde-agent-portfolio"

RESOURCE_GROUP = "rg-agent-platform"
VNET = "vnet-agent-platform"
VNET_RANGE = "10.60.0.0/24"
SUBNET_APPS = "snet-apps"
SUBNET_APPS_RANGE = "10.60.0.0/27"
SUBNET_PE = "snet-private-endpoints"
SUBNET_PE_RANGE = "10.60.0.32/28"
ENVIRONMENT = "cae-agent-platform"
WORKSPACE = "law-agent-platform"

# App names: lowercase letters, digits and single dashes. 3 to 24 characters.
# "--" is not allowed in app names, because "--" joins an app name to its secret name.
APP_NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,22}[a-z0-9]$")
ENV_VAR_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")

# Environment variables with these words must be secrets, never plain values.
SECRET_WORDS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "PASSWD", "HASH", "CONNECTION")


def platform_suffix(subscription_id: str) -> str:
    """6 characters, always the same for one subscription. Makes global names unique."""
    return hashlib.sha256(subscription_id.strip().lower().encode()).hexdigest()[:6]


def registry_name(subscription_id: str) -> str:
    return f"acragentplat{platform_suffix(subscription_id)}"


def vault_name(subscription_id: str) -> str:
    return f"kv-agentplat-{platform_suffix(subscription_id)}"


def is_allowed_subscription(name: str) -> bool:
    """Deny by default: only the exact portfolio subscription name is allowed."""
    return name == PORTFOLIO_SUBSCRIPTION


def valid_app_name(name: str) -> bool:
    return bool(APP_NAME_RE.fullmatch(name)) and "--" not in name


def valid_env_var(name: str) -> bool:
    return bool(ENV_VAR_RE.fullmatch(name))


def looks_secret(env_var: str) -> bool:
    upper = env_var.upper()
    return any(word in upper for word in SECRET_WORDS)


def secret_slug(env_var: str) -> str:
    """API_KEY_HASHES -> api-key-hashes (the name inside the container app)."""
    if not valid_env_var(env_var):
        raise ValueError("invalid environment variable name")
    return env_var.lower().replace("_", "-")


def vault_secret_name(app: str, env_var: str) -> str:
    """helpdesk-agent + API_KEY_HASHES -> helpdesk-agent--api-key-hashes (the name in Key Vault)."""
    if not valid_app_name(app):
        raise ValueError("invalid app name")
    return f"{app}--{secret_slug(env_var)}"


def identity_name(app: str) -> str:
    if not valid_app_name(app):
        raise ValueError("invalid app name")
    return f"id-{app}"
