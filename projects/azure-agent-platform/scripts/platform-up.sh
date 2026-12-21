#!/usr/bin/env bash
# Build the shared, private platform ONCE. Every agent app then runs on it.
#
# Safe to run again: it makes only what is missing, and it sets the security
# settings again each time (so a manual change gets put back).
#
# What it makes (all in resource group rg-agent-platform):
#   - VNet 10.60.0.0/24 with two subnets: snet-apps (/27, for Container Apps)
#     and snet-private-endpoints (/28)
#   - Log Analytics workspace (30 days)
#   - Container registry, Basic tier: admin user off, Entra sign-in only
#   - Key Vault: RBAC, purge protection, public access OFF, private endpoint + private DNS
#   - Audit logs from Key Vault and the registry to Log Analytics
#   - Container Apps environment: internal only (no public IP), workload profiles
#
# Roles it gives (one each, least privilege):
#   - "Key Vault Secrets Officer" -> you, on the Key Vault (so you can write app secrets)
#
# Run: bash scripts/platform-up.sh
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

require_tools az curl
use_portfolio_subscription

say "Subscription: $PORTFOLIO_SUBSCRIPTION ($SUB_ID)"
info "resource group: $RG   region: $LOCATION"
info "registry: $ACR   key vault: $KV   environment: $ENV_NAME"
read -r -p "Build or repair the platform here? Type yes: " ok
[ "$ok" = "yes" ] || die "stopped. Nothing was changed."

exists() { "$@" >/dev/null 2>&1; }

say "Azure CLI extension and services"
az extension add --name containerapp --upgrade --only-show-errors
for ns in Microsoft.App Microsoft.Network Microsoft.KeyVault Microsoft.ContainerRegistry \
          Microsoft.OperationalInsights Microsoft.ManagedIdentity Microsoft.Insights; do
  az provider register --namespace "$ns" --wait
done

say "Resource group"
exists az group show -n "$RG" || az group create -n "$RG" -l "$LOCATION" \
  --tags project=agent-platform managed-by=platform-up -o none

say "Private network"
exists az network vnet show -g "$RG" -n "$VNET" || az network vnet create -g "$RG" -n "$VNET" -l "$LOCATION" \
  --address-prefixes "$VNET_RANGE" -o none
exists az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" || \
  az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" \
    --address-prefixes "$SUBNET_APPS_RANGE" --delegations Microsoft.App/environments -o none
exists az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n "$SUBNET_PE" || \
  az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_PE" \
    --address-prefixes "$SUBNET_PE_RANGE" -o none
SUBNET_APPS_ID="$(az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" --query id -o tsv)"

say "Log Analytics"
exists az monitor log-analytics workspace show -g "$RG" -n "$LAW" || \
  az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$LOCATION" \
    --retention-time "$LAW_RETENTION_DAYS" -o none
LAW_ID="$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query id -o tsv)"
LAW_CUSTOMER_ID="$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)"

say "Container registry (Basic, admin user off)"
exists az acr show -n "$ACR" || az acr create -g "$RG" -n "$ACR" -l "$LOCATION" --sku Basic --admin-enabled false -o none
az acr update -n "$ACR" --admin-enabled false -o none
ACR_ID="$(az acr show -n "$ACR" --query id -o tsv)"

say "Key Vault (RBAC, purge protection, closed to the internet)"
if ! exists az keyvault show -n "$KV"; then
  if [ -n "$(az keyvault list-deleted --query "[?name=='$KV'].name" -o tsv)" ]; then
    info "found the old vault in the recycle bin (soft delete): recovering it"
    az keyvault recover -n "$KV" -o none
  else
    az keyvault create -g "$RG" -n "$KV" -l "$LOCATION" \
      --enable-rbac-authorization true --enable-purge-protection true \
      --public-network-access Disabled --default-action Deny --bypass None -o none
  fi
fi
az keyvault update -n "$KV" --enable-rbac-authorization true \
  --public-network-access Disabled --default-action Deny --bypass None -o none
KV_ID="$(az keyvault show -n "$KV" --query id -o tsv)"
ME="$(az ad signed-in-user show --query id -o tsv)"
grant "$ME" User "Key Vault Secrets Officer" "$KV_ID"

say "Private endpoint and private DNS for Key Vault"
exists az network private-endpoint show -g "$RG" -n "pe-$KV" || \
  az network private-endpoint create -g "$RG" -n "pe-$KV" -l "$LOCATION" --vnet-name "$VNET" --subnet "$SUBNET_PE" \
    --private-connection-resource-id "$KV_ID" --group-id vault --connection-name kv-connection -o none
exists az network private-dns zone show -g "$RG" -n "$KV_DNS_ZONE" || \
  az network private-dns zone create -g "$RG" -n "$KV_DNS_ZONE" -o none
exists az network private-dns link vnet show -g "$RG" -z "$KV_DNS_ZONE" -n kv-dns-link || \
  az network private-dns link vnet create -g "$RG" -z "$KV_DNS_ZONE" -n kv-dns-link -v "$VNET" -e false -o none
# "show" can answer OK even when the zone group is missing, so count it with "list" instead.
ZONE_GROUPS="$(az network private-endpoint dns-zone-group list -g "$RG" --endpoint-name "pe-$KV" \
  --query "length([?name=='kv-zone-group'])" -o tsv)"
if [ "$ZONE_GROUPS" != "1" ]; then
  az network private-endpoint dns-zone-group create -g "$RG" --endpoint-name "pe-$KV" -n kv-zone-group \
    --private-dns-zone "$KV_DNS_ZONE" --zone-name vault -o none
fi
# Prove it: the vault name must point to a private IP in the endpoint subnet. Without it, apps cannot find the vault.
KV_PRIVATE_IP=""
for _ in 1 2 3 4 5 6; do
  KV_PRIVATE_IP="$(az network private-dns record-set a show -g "$RG" -z "$KV_DNS_ZONE" -n "$KV" \
    --query "aRecords[0].ipv4Address" -o tsv 2>/dev/null || true)"
  [ -n "$KV_PRIVATE_IP" ] && break
  sleep 10
done
[[ "$KV_PRIVATE_IP" == 10.60.0.* ]] || die "the private DNS record for $KV is missing. Apps would not find the vault."
info "vault name points to $KV_PRIVATE_IP (private)"

say "Audit logs to Log Analytics"
exists az monitor diagnostic-settings show --name to-log-analytics --resource "$KV_ID" || \
  az monitor diagnostic-settings create --name to-log-analytics --resource "$KV_ID" --workspace "$LAW_ID" \
    --logs '[{"categoryGroup":"audit","enabled":true}]' -o none
exists az monitor diagnostic-settings show --name to-log-analytics --resource "$ACR_ID" || \
  az monitor diagnostic-settings create --name to-log-analytics --resource "$ACR_ID" --workspace "$LAW_ID" \
    --logs '[{"category":"ContainerRegistryLoginEvents","enabled":true},{"category":"ContainerRegistryRepositoryEvents","enabled":true}]' -o none

say "Container Apps environment (internal only: no public IP)"
if ! exists az containerapp env show -g "$RG" -n "$ENV_NAME"; then
  LAW_KEY="$(az monitor log-analytics workspace get-shared-keys -g "$RG" -n "$LAW" --query primarySharedKey -o tsv)"
  az containerapp env create -g "$RG" -n "$ENV_NAME" -l "$LOCATION" \
    --enable-workload-profiles true --internal-only true \
    --infrastructure-subnet-resource-id "$SUBNET_APPS_ID" \
    --logs-destination log-analytics --logs-workspace-id "$LAW_CUSTOMER_ID" --logs-workspace-key "$LAW_KEY" -o none
  unset LAW_KEY
fi
INTERNAL="$(az containerapp env show -g "$RG" -n "$ENV_NAME" --query properties.vnetConfiguration.internal -o tsv)"
[ "$INTERNAL" = "true" ] || die "the environment $ENV_NAME is NOT internal. Delete it and run this script again."

say "Done. The platform is ready."
info "Nothing in it is reachable from the internet."
info "Idle cost is about 13 to 15 USD a month (see docs/cost.md)."
info "Next: check it with  bash scripts/platform-check.sh"
