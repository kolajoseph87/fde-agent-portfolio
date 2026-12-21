#!/usr/bin/env bash
# Deploy (or update) ONE app on the shared platform.
#
# Each app gets:
#   - its own user-assigned managed identity: id-<app>
#   - its own secrets in the shared Key Vault, named <app>--<secret>
#   - least-privilege roles, each on ONE resource:
#       "AcrPull"                -> the app identity, on the platform registry
#       "Key Vault Secrets User" -> the app identity, on EACH of its own secrets (not the whole vault)
#   - internal ingress only, HTTPS only, min replicas 0 (off when idle, so it costs almost nothing)
#
# Usage:
#   bash scripts/app-deploy.sh --app NAME --source FOLDER [options]
#
# Options:
#   --port N               port the app listens on (default 8000)
#   --env NAME=VALUE       a plain setting. Repeat for more. Names that look secret are refused.
#   --secret NAME          a secret. You type the value (hidden). Repeat for more.
#   --secret NAME=@FILE    a secret read from a file (for scripts). The file is never changed.
#   --context DIR          build context (default: --source). Use the parent folder when the
#                          image needs files next to the app, like a shared package
#   --dockerfile PATH      Dockerfile path inside the context (default: Dockerfile)
#   --max-replicas N       default 1
#   --cpu N --memory N     default 0.5 and 1.0Gi
#
# Example:
#   bash scripts/app-deploy.sh --app helpdesk-agent --source ../secure-helpdesk-agent \
#     --env APP_ENV=prod --env LLM_PROVIDER=mock --secret API_KEY_HASHES
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

APP=""; SOURCE=""; CONTEXT=""; DOCKERFILE="Dockerfile"; PORT=8000; MAX_REPLICAS=1; CPU=0.5; MEMORY=1.0Gi
PLAIN_ENVS=(); SECRET_SPECS=()

usage() { sed -n '2,26p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }
while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="${2:-}"; shift 2 ;;
    --source) SOURCE="${2:-}"; shift 2 ;;
    --context) CONTEXT="${2:-}"; shift 2 ;;
    --dockerfile) DOCKERFILE="${2:-}"; shift 2 ;;
    --port) PORT="${2:-}"; shift 2 ;;
    --env) PLAIN_ENVS+=("${2:-}"); shift 2 ;;
    --secret) SECRET_SPECS+=("${2:-}"); shift 2 ;;
    --max-replicas) MAX_REPLICAS="${2:-}"; shift 2 ;;
    --cpu) CPU="${2:-}"; shift 2 ;;
    --memory) MEMORY="${2:-}"; shift 2 ;;
    -h|--help) usage ;;
    *) die "unknown option: $1 (see --help)" ;;
  esac
done

say "Checking the inputs"
valid_app_name "$APP" || die "--app must be 3 to 24 lowercase letters, digits or single dashes"
[ -n "$SOURCE" ] && [ -d "$SOURCE" ] || die "--source must be the app's folder"
CONTEXT="${CONTEXT:-$SOURCE}"
[[ "$DOCKERFILE" != /* && "$DOCKERFILE" != *..* ]] || die "--dockerfile must be a path inside the context"
[ -f "$CONTEXT/$DOCKERFILE" ] || die "no Dockerfile at $CONTEXT/$DOCKERFILE"
[[ "$PORT" =~ ^[0-9]{2,5}$ ]] || die "--port must be a number"
[[ "$MAX_REPLICAS" =~ ^[1-9][0-9]?$ ]] || die "--max-replicas must be 1 to 99"

for e in "${PLAIN_ENVS[@]+"${PLAIN_ENVS[@]}"}"; do
  name="${e%%=*}"
  [[ "$e" == *=* ]] || die "--env needs NAME=VALUE (got '$name')"
  valid_env_var "$name" || die "bad setting name: $name"
  [ "$name" != "AZURE_CLIENT_ID" ] || die "AZURE_CLIENT_ID is set by this script"
  if looks_secret "$name"; then die "'$name' looks like a secret. Use --secret $name instead of --env."; fi
done

SECRET_NAMES=(); SECRET_FILES=()
TMP_DIR="$(mktemp -d)"; chmod 700 "$TMP_DIR"
cleanup() { kv_close; rm -rf "$TMP_DIR"; }
trap cleanup EXIT INT TERM

for s in "${SECRET_SPECS[@]+"${SECRET_SPECS[@]}"}"; do
  name="${s%%=*}"
  valid_env_var "$name" || die "bad secret name: $name"
  file="$TMP_DIR/$(secret_slug "$name")"
  if [[ "$s" == *=@* ]]; then
    src="${s#*=@}"
    [ -f "$src" ] || die "secret file not found for $name"
    (umask 077; cat "$src" > "$file")
  else
    read -r -s -p "Value for secret $name (hidden): " value; echo
    (umask 077; printf '%s' "$value" > "$file")
    unset value
  fi
  [ -s "$file" ] || die "secret $name is empty"
  SECRET_NAMES+=("$name"); SECRET_FILES+=("$file")
done

require_tools az curl git
use_portfolio_subscription
az extension add --name containerapp --upgrade --only-show-errors
az containerapp env show -g "$RG" -n "$ENV_NAME" -o none 2>/dev/null || die "the platform is not built yet. Run: bash scripts/platform-up.sh"
ENV_ID="$(az containerapp env show -g "$RG" -n "$ENV_NAME" --query id -o tsv)"
ACR_ID="$(az acr show -n "$ACR" --query id -o tsv)"
KV_ID="$(az keyvault show -n "$KV" --query id -o tsv)"

if az containerapp show -g "$RG" -n "$APP" -o none 2>/dev/null; then
  EXISTS=1
  CURRENT_ENV="$(az containerapp show -g "$RG" -n "$APP" --query properties.managedEnvironmentId -o tsv)"
  [ "$(printf '%s' "$CURRENT_ENV" | tr '[:upper:]' '[:lower:]')" = "$(printf '%s' "$ENV_ID" | tr '[:upper:]' '[:lower:]')" ] \
    || die "an app called $APP exists outside the platform environment"
else
  EXISTS=0
fi

say "Identity for $APP"
IDENTITY="id-$APP"
az identity show -g "$RG" -n "$IDENTITY" -o none 2>/dev/null || az identity create -g "$RG" -n "$IDENTITY" -l "$LOCATION" -o none
ID_RES="$(az identity show -g "$RG" -n "$IDENTITY" --query id -o tsv)"
ID_PRINCIPAL="$(az identity show -g "$RG" -n "$IDENTITY" --query principalId -o tsv)"
ID_CLIENT="$(az identity show -g "$RG" -n "$IDENTITY" --query clientId -o tsv)"
grant "$ID_PRINCIPAL" ServicePrincipal "AcrPull" "$ACR_ID"

say "Building the image in Azure (context $CONTEXT, Dockerfile $DOCKERFILE)"
TAG="$(git -C "$SOURCE" rev-parse --short HEAD 2>/dev/null || date +%Y%m%d%H%M%S)"
if [ -n "$(git -C "$SOURCE" status --porcelain 2>/dev/null)" ]; then TAG="$TAG-dirty-$(date +%Y%m%d%H%M%S)"; fi
az acr build -r "$ACR" -t "$APP:$TAG" -f "$DOCKERFILE" "$CONTEXT" -o none
IMAGE="$ACR.azurecr.io/$APP:$TAG"
info "image: $IMAGE"

CA_SECRETS=(); CA_ENVS=("AZURE_CLIENT_ID=$ID_CLIENT")
for e in "${PLAIN_ENVS[@]+"${PLAIN_ENVS[@]}"}"; do CA_ENVS+=("$e"); done

if [ "${#SECRET_NAMES[@]}" -gt 0 ]; then
  say "Storing ${#SECRET_NAMES[@]} secret(s) in Key Vault"
  kv_open_for_me
  i=0
  while [ "$i" -lt "${#SECRET_NAMES[@]}" ]; do
    name="${SECRET_NAMES[$i]}"; slug="$(secret_slug "$name")"; kv_name="$APP--$slug"
    # Keep the exact version: Container Apps caches "latest" for up to 30 minutes, so a new value
    # could be ignored. A versioned address changes with every new value, so it is always picked up.
    secret_uri="$(retry az keyvault secret set --vault-name "$KV" -n "$kv_name" --file "${SECRET_FILES[$i]}" \
      --encoding utf-8 --query id -o tsv)"
    [[ "$secret_uri" == "https://$KV.vault.azure.net/secrets/$kv_name/"* ]] || die "unexpected secret address for $kv_name"
    info "stored $kv_name"
    grant "$ID_PRINCIPAL" ServicePrincipal "Key Vault Secrets User" "$KV_ID/secrets/$kv_name"
    CA_SECRETS+=("$slug=keyvaultref:$secret_uri,identityref:$ID_RES")
    CA_ENVS+=("$name=secretref:$slug")
    i=$((i + 1))
  done
  kv_close
  rm -rf "$TMP_DIR"; mkdir -p "$TMP_DIR"
fi

if [ "$ROLES_CHANGED" = "1" ]; then
  info "waiting 60 seconds for new roles to apply..."
  sleep 60
fi

if [ "$EXISTS" = "0" ]; then
  say "Creating the app (internal ingress, min replicas 0)"
  SECRET_ARGS=()
  if [ "${#CA_SECRETS[@]}" -gt 0 ]; then SECRET_ARGS=(--secrets "${CA_SECRETS[@]}"); fi
  retry az containerapp create -g "$RG" -n "$APP" --environment "$ENV_NAME" \
    --workload-profile-name Consumption \
    --image "$IMAGE" --registry-server "$ACR.azurecr.io" --registry-identity "$ID_RES" \
    --user-assigned "$ID_RES" \
    "${SECRET_ARGS[@]+"${SECRET_ARGS[@]}"}" --env-vars "${CA_ENVS[@]}" \
    --ingress internal --target-port "$PORT" --transport auto --allow-insecure false \
    --min-replicas 0 --max-replicas "$MAX_REPLICAS" --cpu "$CPU" --memory "$MEMORY" -o none
else
  say "Updating the app"
  if [ "${#CA_SECRETS[@]}" -gt 0 ]; then
    az containerapp secret set -g "$RG" -n "$APP" --secrets "${CA_SECRETS[@]}" -o none
  fi
  az containerapp ingress update -g "$RG" -n "$APP" --type internal --target-port "$PORT" --allow-insecure false -o none
  # A new revision makes the app load the new secret values now, not later.
  if [ "${#CA_SECRETS[@]}" -gt 0 ]; then CA_ENVS+=("SECRETS_UPDATED_AT=$(date -u +%Y%m%dT%H%M%SZ)"); fi
  retry az containerapp update -g "$RG" -n "$APP" --image "$IMAGE" --set-env-vars "${CA_ENVS[@]}" \
    --min-replicas 0 --max-replicas "$MAX_REPLICAS" --cpu "$CPU" --memory "$MEMORY" -o none
fi

say "Done: $APP is deployed and OFF (min replicas 0)"
info "It has a private address only. It cannot be reached from the internet."
info "Test it:  bash scripts/app-test.sh --app $APP"
