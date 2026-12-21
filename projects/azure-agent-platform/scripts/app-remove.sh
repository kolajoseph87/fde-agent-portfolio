#!/usr/bin/env bash
# Remove ONE app from the platform: the app, its role assignments, its secrets and its identity.
# The platform itself stays.
#
# Note: with purge protection on, deleted secrets stay in the vault's recycle bin (soft delete)
# for 90 days. Nobody can read them there without the right role. Deploying the same app again
# needs a new secret value or "az keyvault secret recover".
#
# Usage: bash scripts/app-remove.sh --app NAME
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

APP=""
while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="${2:-}"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done
valid_app_name "$APP" || die "--app is missing or not a valid app name"

require_tools az curl
use_portfolio_subscription
read -r -p "Remove app '$APP' and its secrets? Type the app name to confirm: " ok
[ "$ok" = "$APP" ] || die "stopped. Nothing was changed."
trap kv_close EXIT INT TERM

IDENTITY="id-$APP"
PRINCIPAL="$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv 2>/dev/null || true)"

say "App"
az containerapp delete -g "$RG" -n "$APP" --yes -o none 2>/dev/null || info "no app called $APP"

if [ -n "$PRINCIPAL" ]; then
  say "Role assignments"
  ids="$(az role assignment list --all --query "[?principalId=='$PRINCIPAL'].id" -o tsv)"
  for id in $ids; do az role assignment delete --ids "$id" -o none; done
fi

say "Secrets ($APP--*)"
kv_open_for_me
names="$(retry az keyvault secret list --vault-name "$KV" --query "[?starts_with(name, '$APP--')].name" -o tsv)"
for n in $names; do az keyvault secret delete --vault-name "$KV" -n "$n" -o none; info "deleted $n"; done
kv_close

say "Identity"
az identity delete -g "$RG" -n "$IDENTITY" -o none 2>/dev/null || info "no identity called $IDENTITY"

say "Done: $APP is removed. The platform is still there."
