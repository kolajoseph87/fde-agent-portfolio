#!/usr/bin/env bash
# Measure: take a read-only snapshot of a resource group and check it against the platform rules.
#
# Usage:
#   bash scripts/platform-check.sh                                  checks rg-agent-platform
#   bash scripts/platform-check.sh --rg rg-helpdesk-agent-demo      checks any resource group
#   bash scripts/platform-check.sh --out snapshots/before           choose the folder
#
# It only READS from Azure. It changes nothing.
# Needs the project's Python: run "source .venv/bin/activate" first.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

CHECK_RG="$RG"; OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --rg) CHECK_RG="${2:-}"; shift 2 ;;
    --out) OUT="${2:-}"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done
RG_RE='^[A-Za-z0-9._()-]{1,90}$'
[[ "$CHECK_RG" =~ $RG_RE ]] || die "bad resource group name"
OUT="${OUT:-snapshots/$CHECK_RG-$(date +%Y%m%d-%H%M%S)}"

require_tools az jq
python -c "import agent_platform" 2>/dev/null || die "run 'source .venv/bin/activate' first (and 'pip install -e .' once)"
use_portfolio_subscription
[ "$(az group exists -n "$CHECK_RG")" = "true" ] || die "resource group $CHECK_RG not found"

mkdir -p "$OUT/roles"; chmod 700 "$OUT"
say "Snapshot of $CHECK_RG into $OUT (read only)"

VNET_NAME="$(az network vnet list -g "$CHECK_RG" --query "[0].name" -o tsv)"
if [ -n "$VNET_NAME" ]; then az network vnet show -g "$CHECK_RG" -n "$VNET_NAME" > "$OUT/vnet.json"; fi
az containerapp env list -g "$CHECK_RG" --query "[0]" > "$OUT/environment.json"
az acr list -g "$CHECK_RG" --query "[0]" > "$OUT/registry.json"
az monitor log-analytics workspace list -g "$CHECK_RG" --query "[0]" > "$OUT/workspace.json"

KV_NAME="$(az keyvault list -g "$CHECK_RG" --query "[0].name" -o tsv)"
VAULT_ID=""
if [ -n "$KV_NAME" ]; then
  az keyvault show -n "$KV_NAME" > "$OUT/keyvault.json"
  VAULT_ID="$(jq -r .id "$OUT/keyvault.json")"
  az monitor diagnostic-settings list --resource "$VAULT_ID" > "$OUT/keyvault-diagnostics.json"
  az network private-dns record-set a list -g "$CHECK_RG" -z "$KV_DNS_ZONE" > "$OUT/keyvault-dns.json" 2>/dev/null || true
fi
REGISTRY_ID="$(jq -r '.id // ""' "$OUT/registry.json" 2>/dev/null || true)"

az containerapp list -g "$CHECK_RG" > "$OUT/apps.json"
jq -r '.[] | .name as $n | (.identity.userAssignedIdentities // {} | to_entries[] | "\($n) \(.value.principalId)")' \
  "$OUT/apps.json" | while read -r app principal; do
    valid_app_name "$app" || continue
    az role assignment list --all --query "[?principalId=='$principal']" > "$OUT/roles/$app.json"
  done

jq -n --arg v "$VAULT_ID" --arg r "$REGISTRY_ID" --arg g "$CHECK_RG" \
  '{vault_id: $v, registry_id: $r, resource_group: $g}' > "$OUT/meta.json"

say "Results"
python -m agent_platform check "$OUT" --save "$OUT/report.json"
