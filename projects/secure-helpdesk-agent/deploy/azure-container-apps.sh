#!/usr/bin/env bash
# Deploy the Secure IT Service Desk Agent to Azure Container Apps
# with NO inbound internet access, and outbound internet allowed.
# Works in bash on macOS or WSL. Needs: az CLI (logged in), openssl, curl.
#
# Network design (see docs/adr/0002-private-network.md):
#   - The Container Apps environment lives in a private VNet subnet and is
#     internal-only: it has no public IP. The app's ingress is internal.
#   - Outbound internet works (downloads, AI model APIs).
#   - Key Vault: public network access OFF. The app reaches it through a
#     private endpoint. Your own IP is allowed only while this script stores
#     the secrets, then the vault is closed to the internet.
#   - Container registry (Basic): public endpoint stays on, but locked:
#     Entra ID sign-in only, admin user off, no anonymous pull.
#     Fully private needs the Premium tier (about 50 USD a month).
#
# Other security design:
#   - No secrets in code, image or command history. Only API key hashes are stored.
#   - The app pulls its image and reads secrets with a user-assigned managed identity.
#   - Logs go to Log Analytics.
#
# Roles this script assigns (least privilege, scoped to one resource each):
#   - "AcrPull"                         -> app identity, on the container registry
#   - "Key Vault Secrets User"          -> app identity, on the key vault (read secrets)
#   - "Key Vault Secrets Officer"       -> you (signed-in user), on the key vault (write secrets)
#   - "Cognitive Services OpenAI User"  -> app identity, on your Azure OpenAI resource (only if set)
set -euo pipefail

# ---------- settings (change these) ----------
LOCATION="${LOCATION:-centralus}"
RG="${RG:-rg-helpdesk-agent-demo}"
SUFFIX="${SUFFIX:-$(openssl rand -hex 3)}"
APP="helpdesk-agent"
ACR="acrhelpdesk${SUFFIX}"
KV="kv-helpdesk-${SUFFIX}"
LAW="law-helpdesk-${SUFFIX}"
ENV_NAME="cae-helpdesk-${SUFFIX}"
IDENTITY="id-helpdesk-agent"
VNET="vnet-helpdesk"
SUBNET_APPS="snet-apps"            # Container Apps environment (delegated)
SUBNET_PE="snet-private-endpoints" # private endpoints
LLM_PROVIDER="${LLM_PROVIDER:-mock}"                  # mock | azure_openai | anthropic | openai
AZURE_OPENAI_RESOURCE_ID="${AZURE_OPENAI_RESOURCE_ID:-}"  # needed for azure_openai
AZURE_OPENAI_ENDPOINT="${AZURE_OPENAI_ENDPOINT:-}"
AZURE_OPENAI_DEPLOYMENT="${AZURE_OPENAI_DEPLOYMENT:-}"
# ---------------------------------------------

cd "$(dirname "$0")/.."

echo "Subscription: $(az account show --query name -o tsv)"
read -r -p "Deploy into this subscription? Type yes: " ok
[ "$ok" = "yes" ] || { echo "Stopped."; exit 1; }

# Safe re-runs: never deploy on top of an old attempt (each run makes new random names).
if [ "$(az group exists -n "$RG")" = "true" ]; then
  echo "Resource group $RG already exists from an earlier run."
  echo "Delete it first, wait until it is gone, then run this script again:"
  echo "  az group delete -n $RG --yes"
  exit 1
fi

az extension add --name containerapp --upgrade --only-show-errors
for ns in Microsoft.App Microsoft.OperationalInsights Microsoft.Network Microsoft.KeyVault Microsoft.ContainerRegistry; do
  az provider register --namespace "$ns" --wait
done

echo "==> Resource group"
az group create -n "$RG" -l "$LOCATION" -o none

echo "==> Private network"
az network vnet create -g "$RG" -n "$VNET" -l "$LOCATION" --address-prefixes 10.40.0.0/16 -o none
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" \
  --address-prefixes 10.40.0.0/27 --delegations Microsoft.App/environments -o none
az network vnet subnet create -g "$RG" --vnet-name "$VNET" -n "$SUBNET_PE" \
  --address-prefixes 10.40.1.0/27 -o none
SUBNET_APPS_ID=$(az network vnet subnet show -g "$RG" --vnet-name "$VNET" -n "$SUBNET_APPS" --query id -o tsv)

echo "==> Log Analytics"
az monitor log-analytics workspace create -g "$RG" -n "$LAW" -l "$LOCATION" -o none
LAW_ID=$(az monitor log-analytics workspace show -g "$RG" -n "$LAW" --query customerId -o tsv)
LAW_KEY=$(az monitor log-analytics workspace get-shared-keys -g "$RG" -n "$LAW" --query primarySharedKey -o tsv)

echo "==> Managed identity"
az identity create -g "$RG" -n "$IDENTITY" -o none
ID_RES=$(az identity show -g "$RG" -n "$IDENTITY" --query id -o tsv)
ID_PRINCIPAL=$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv)
ID_CLIENT=$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)

echo "==> Container registry (admin user off, no anonymous pull) and image build in Azure"
az acr create -g "$RG" -n "$ACR" --sku Basic --admin-enabled false -o none
ACR_ID=$(az acr show -n "$ACR" --query id -o tsv)
az role assignment create --assignee-object-id "$ID_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "AcrPull" --scope "$ACR_ID" -o none
TAG="$(git rev-parse --short HEAD 2>/dev/null || date +%Y%m%d%H%M)"
az acr build -r "$ACR" -t "$APP:$TAG" . -o none
IMAGE="$ACR.azurecr.io/$APP:$TAG"

echo "==> Key Vault (RBAC, purge protection, closed to the internet except your IP for now)"
MY_IP="$(curl -fsS https://api.ipify.org)"
az keyvault create -g "$RG" -n "$KV" -l "$LOCATION" --enable-rbac-authorization true \
  --enable-purge-protection true --default-action Deny --bypass None \
  --network-acls-ips "$MY_IP/32" -o none
KV_ID=$(az keyvault show -n "$KV" --query id -o tsv)
ME=$(az ad signed-in-user show --query id -o tsv)
az role assignment create --assignee-object-id "$ME" --assignee-principal-type User \
  --role "Key Vault Secrets Officer" --scope "$KV_ID" -o none
az role assignment create --assignee-object-id "$ID_PRINCIPAL" --assignee-principal-type ServicePrincipal \
  --role "Key Vault Secrets User" --scope "$KV_ID" -o none

echo "==> Private endpoint and private DNS for Key Vault"
az network private-endpoint create -g "$RG" -n "pe-$KV" --vnet-name "$VNET" --subnet "$SUBNET_PE" \
  --private-connection-resource-id "$KV_ID" --group-id vault --connection-name "kv-connection" -o none
az network private-dns zone create -g "$RG" -n privatelink.vaultcore.azure.net -o none
az network private-dns link vnet create -g "$RG" -z privatelink.vaultcore.azure.net \
  -n kv-dns-link -v "$VNET" -e false -o none
az network private-endpoint dns-zone-group create -g "$RG" --endpoint-name "pe-$KV" -n kv-zone-group \
  --private-dns-zone privatelink.vaultcore.azure.net --zone-name vault -o none

echo "    waiting 60s for role assignments to apply..."
sleep 60

echo "==> API keys (only hashes are stored)"
make_key() { openssl rand -base64 32 | tr -d '=+/\n'; }
hash_key() { if command -v sha256sum >/dev/null; then printf '%s' "$1" | sha256sum | cut -d' ' -f1; else printf '%s' "$1" | shasum -a 256 | cut -d' ' -f1; fi; }
AGENT_KEY=$(make_key); APPROVER1_KEY=$(make_key); APPROVER2_KEY=$(make_key)
HASHES="agent:$(hash_key "$AGENT_KEY"),approver:$(hash_key "$APPROVER1_KEY"),approver:$(hash_key "$APPROVER2_KEY")"
az keyvault secret set --vault-name "$KV" -n api-key-hashes --value "$HASHES" -o none
HASH_URI=$(az keyvault secret show --vault-name "$KV" -n api-key-hashes --query id -o tsv)

SECRETS=("api-key-hashes=keyvaultref:${HASH_URI},identityref:${ID_RES}")
ENVVARS=("APP_ENV=prod" "LLM_PROVIDER=$LLM_PROVIDER" "API_KEY_HASHES=secretref:api-key-hashes" "AZURE_CLIENT_ID=$ID_CLIENT")

if [[ "$LLM_PROVIDER" == "azure_openai" ]]; then
  : "${AZURE_OPENAI_RESOURCE_ID:?set AZURE_OPENAI_RESOURCE_ID}" "${AZURE_OPENAI_ENDPOINT:?set AZURE_OPENAI_ENDPOINT}" "${AZURE_OPENAI_DEPLOYMENT:?set AZURE_OPENAI_DEPLOYMENT}"
  az role assignment create --assignee-object-id "$ID_PRINCIPAL" --assignee-principal-type ServicePrincipal \
    --role "Cognitive Services OpenAI User" --scope "$AZURE_OPENAI_RESOURCE_ID" -o none
  ENVVARS+=("AZURE_OPENAI_ENDPOINT=$AZURE_OPENAI_ENDPOINT" "AZURE_OPENAI_DEPLOYMENT=$AZURE_OPENAI_DEPLOYMENT")
elif [[ "$LLM_PROVIDER" == "anthropic" || "$LLM_PROVIDER" == "openai" ]]; then
  read -r -s -p "Paste your ${LLM_PROVIDER} API key (hidden): " PROVIDER_KEY; echo
  az keyvault secret set --vault-name "$KV" -n llm-api-key --value "$PROVIDER_KEY" -o none
  unset PROVIDER_KEY
  KEY_URI=$(az keyvault secret show --vault-name "$KV" -n llm-api-key --query id -o tsv)
  SECRETS+=("llm-api-key=keyvaultref:${KEY_URI},identityref:${ID_RES}")
  VAR_NAME=$([[ "$LLM_PROVIDER" == "anthropic" ]] && echo ANTHROPIC_API_KEY || echo OPENAI_API_KEY)
  ENVVARS+=("$VAR_NAME=secretref:llm-api-key")
fi

echo "==> Close Key Vault to the internet"
az keyvault network-rule remove -n "$KV" --ip-address "$MY_IP/32" -o none
az keyvault update -n "$KV" --public-network-access Disabled -o none

echo "==> Container Apps environment (in the VNet, internal only: no public IP)"
az containerapp env create -g "$RG" -n "$ENV_NAME" -l "$LOCATION" \
  --logs-workspace-id "$LAW_ID" --logs-workspace-key "$LAW_KEY" \
  --infrastructure-subnet-resource-id "$SUBNET_APPS_ID" \
  --internal-only true --enable-workload-profiles true -o none

echo "==> Container app (internal ingress only)"
az containerapp create -g "$RG" -n "$APP" --environment "$ENV_NAME" \
  --workload-profile-name Consumption \
  --image "$IMAGE" --registry-server "$ACR.azurecr.io" --registry-identity "$ID_RES" \
  --user-assigned "$ID_RES" \
  --secrets "${SECRETS[@]}" --env-vars "${ENVVARS[@]}" \
  --ingress internal --target-port 8000 --transport auto --allow-insecure false \
  --min-replicas 1 --max-replicas 1 --cpu 0.5 --memory 1.0Gi -o none

FQDN=$(az containerapp show -g "$RG" -n "$APP" --query properties.configuration.ingress.fqdn -o tsv)
echo
echo "Deployed with a PRIVATE address only: https://$FQDN"
echo "It cannot be reached from the internet. That is on purpose."
echo
echo "Your API keys are shown ONCE. Save them in your password manager now. Do not paste them into chat:"
echo "  agent     : $AGENT_KEY"
echo "  approver 1: $APPROVER1_KEY"
echo "  approver 2: $APPROVER2_KEY"
echo
echo "Test it from inside the app (it asks for the agent key):"
echo "  az containerapp exec -g $RG -n $APP --command \"python scripts/selftest.py\""
echo
echo "Prove it is not public (this should fail to connect):"
echo "  curl -m 10 https://$FQDN/health"
echo
echo "Remove everything when done:  az group delete -n $RG --yes --no-wait"
