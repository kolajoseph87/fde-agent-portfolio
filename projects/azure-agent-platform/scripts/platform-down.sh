#!/usr/bin/env bash
# Delete the WHOLE platform and every app on it. Use only when you are finished.
# It takes 30 to 45 minutes (a VNet-integrated Container Apps environment is slow to delete).
# Key Vault goes to the recycle bin (soft delete). platform-up.sh recovers it next time.
#
# Usage: bash scripts/platform-down.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

require_tools az
use_portfolio_subscription
[ "$(az group exists -n "$RG")" = "true" ] || die "$RG does not exist. Nothing to delete."

say "This deletes $RG and EVERYTHING in it:"
az resource list -g "$RG" --query "[].{name:name, type:type}" -o table
read -r -p "Type the resource group name to confirm: " ok
[ "$ok" = "$RG" ] || die "stopped. Nothing was changed."

az group delete -n "$RG" --yes --no-wait
say "Delete started. Check progress with:  az group exists -n $RG"
info "It says 'false' when it is gone (30 to 45 minutes)."
