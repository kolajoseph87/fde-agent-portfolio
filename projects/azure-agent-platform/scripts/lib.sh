# shellcheck shell=bash disable=SC2034
# (SC2034: these names are used by the scripts that source this file.)
# Shared names, safety checks and helpers. Every script sources this file. Do not run it on its own.
# The same names and rules live in src/agent_platform/names.py. A test checks that both agree.

PORTFOLIO_SUBSCRIPTION="fde-agent-portfolio"
LOCATION="${LOCATION:-centralus}"

RG="rg-agent-platform"
VNET="vnet-agent-platform"
VNET_RANGE="10.60.0.0/24"
SUBNET_APPS="snet-apps"
SUBNET_APPS_RANGE="10.60.0.0/27"
SUBNET_PE="snet-private-endpoints"
SUBNET_PE_RANGE="10.60.0.32/28"
ENV_NAME="cae-agent-platform"
LAW="law-agent-platform"
LAW_RETENTION_DAYS=30
KV_DNS_ZONE="privatelink.vaultcore.azure.net"

say()  { printf '\n==> %s\n' "$*"; }
info() { printf '    %s\n' "$*"; }
die()  { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

require_tools() {
  local t
  for t in "$@"; do
    command -v "$t" >/dev/null 2>&1 || die "missing tool: $t (install it with Homebrew: brew install $t)"
  done
}

sha256_hex() {
  if command -v sha256sum >/dev/null 2>&1; then sha256sum | cut -d' ' -f1; else shasum -a 256 | cut -d' ' -f1; fi
}

# 6 characters, always the same for one subscription. Makes the global names unique.
platform_suffix() {
  printf '%s' "$1" | tr -d '[:space:]' | tr '[:upper:]' '[:lower:]' | sha256_hex | cut -c1-6
}

# App names: lowercase letters, digits and single dashes, 3 to 24 characters. No "--".
valid_app_name() {
  [[ "$1" =~ ^[a-z][a-z0-9-]{1,22}[a-z0-9]$ ]] && [[ "$1" != *--* ]]
}

valid_env_var() {
  [[ "$1" =~ ^[A-Z][A-Z0-9_]{1,63}$ ]]
}

# Environment variables with these words must be secrets, never plain values.
looks_secret() {
  local upper
  upper="$(printf '%s' "$1" | tr '[:lower:]' '[:upper:]')"
  [[ "$upper" == *KEY* || "$upper" == *SECRET* || "$upper" == *TOKEN* || "$upper" == *PASSWORD* \
    || "$upper" == *PASSWD* || "$upper" == *HASH* || "$upper" == *CONNECTION* ]]
}

# API_KEY_HASHES -> api-key-hashes
secret_slug() {
  printf '%s' "$1" | tr '[:upper:]' '[:lower:]' | tr '_' '-'
}

# Allow-list: stop unless the signed-in subscription is the portfolio one. Never switch on our own.
use_portfolio_subscription() {
  local name
  name="$(az account show --query name -o tsv 2>/dev/null)" || die "you are not signed in. Run: az login"
  if [ "$name" != "$PORTFOLIO_SUBSCRIPTION" ]; then
    die "the current subscription is '$name'. This only runs in '$PORTFOLIO_SUBSCRIPTION'.
Run: az account set --subscription $PORTFOLIO_SUBSCRIPTION"
  fi
  SUB_ID="$(az account show --query id -o tsv)"
  SUFFIX="$(platform_suffix "$SUB_ID")"
  ACR="acragentplat${SUFFIX}"
  KV="kv-agentplat-${SUFFIX}"
}

# Run a command; if it fails, wait and try again (Azure changes can take a minute to apply).
retry() {
  local n=0
  until "$@"; do
    n=$((n + 1))
    [ "$n" -ge 8 ] && return 1
    info "not ready yet, trying again in 15 seconds ($n of 7)..." >&2
    sleep 15
  done
}

# An ISO date N days from now (macOS and Linux).
date_in_days() {
  date -u -v+"$1"d +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -u -d "+$1 days" +%Y-%m-%dT%H:%M:%SZ
}

clipboard_copy() {
  if command -v pbcopy >/dev/null 2>&1; then pbcopy
  elif command -v wl-copy >/dev/null 2>&1; then wl-copy
  elif command -v xclip >/dev/null 2>&1; then xclip -selection clipboard
  else return 1; fi
}

clipboard_read() {
  if command -v pbpaste >/dev/null 2>&1; then pbpaste
  elif command -v wl-paste >/dev/null 2>&1; then wl-paste
  elif command -v xclip >/dev/null 2>&1; then xclip -selection clipboard -o
  else return 1; fi
}

# Copy the stored key <app>--key-<name> to the clipboard for 60 seconds. Never prints it.
# The caller must have "trap kv_close" (or a cleanup that calls it) set.
CLIPBOARD_SECONDS=60
copy_key_to_clipboard() {
  local name="$1--key-$2" value
  printf '' | clipboard_copy 2>/dev/null || die "no clipboard tool found (pbcopy, wl-copy or xclip). The key is never printed, so one is needed."
  kv_open_for_me
  value="$(retry az keyvault secret show --vault-name "$KV" -n "$name" --query value -o tsv)" \
    || die "could not read $name. Was the app deployed with stored keys?"
  kv_close
  [ -n "$value" ] || die "$name is empty"
  printf '%s' "$value" | clipboard_copy
  ( sleep "$CLIPBOARD_SECONDS"
    if [ "$(clipboard_read 2>/dev/null)" = "$value" ]; then printf '' | clipboard_copy; fi ) >/dev/null 2>&1 &
  value=""
  info "copied $name to your clipboard. Paste it with Cmd+V. It is cleared in $CLIPBOARD_SECONDS seconds."
}

# Give a role once. No Graph lookup, so it works right after a new identity is made.
ROLES_CHANGED=0
grant() {
  local principal="$1" type="$2" role="$3" scope="$4" n
  n="$(az role assignment list --scope "$scope" \
        --query "length([?principalId=='$principal' && roleDefinitionName=='$role'])" -o tsv)"
  if [ "$n" = "0" ]; then
    retry az role assignment create --assignee-object-id "$principal" --assignee-principal-type "$type" \
      --role "$role" --scope "$scope" -o none
    info "gave '$role'"
    ROLES_CHANGED=1
  fi
}

# Key Vault is closed to the internet. Open it for YOUR IP only, while secrets are written.
# Always pair with kv_close in a trap, so it closes even if something fails.
KV_IS_OPEN=0
MY_IP=""
kv_open_for_me() {
  MY_IP="$(curl -fsS --max-time 10 https://api.ipify.org)" || die "could not find your public IP address"
  [[ "$MY_IP" =~ ^[0-9]{1,3}(\.[0-9]{1,3}){3}$ ]] || die "unexpected IP address from api.ipify.org"
  info "opening Key Vault for $MY_IP only"
  KV_IS_OPEN=1
  az keyvault network-rule add -n "$KV" --ip-address "$MY_IP/32" -o none
  az keyvault update -n "$KV" --public-network-access Enabled --default-action Deny --bypass None -o none
}

kv_close() {
  [ "$KV_IS_OPEN" = "1" ] || return 0
  if [ -n "$MY_IP" ]; then
    az keyvault network-rule remove -n "$KV" --ip-address "$MY_IP/32" -o none || true
  fi
  if az keyvault update -n "$KV" --public-network-access Disabled -o none; then
    KV_IS_OPEN=0
    info "Key Vault is closed to the internet again"
  else
    printf '\nWARNING: Key Vault may still be open. Close it now:\n  az keyvault update -n %s --public-network-access Disabled\n' "$KV" >&2
  fi
}
