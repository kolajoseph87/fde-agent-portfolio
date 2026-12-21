#!/usr/bin/env bash
# Put the secure-helpdesk-agent on the shared platform.
#
# It makes 3 new API keys (1 agent, 2 approvers):
#   - the app gets only their SHA-256 hashes (secret API_KEY_HASHES)
#   - the keys themselves are stored in Key Vault for you, never shown on screen:
#       helpdesk-agent--key-agent, helpdesk-agent--key-approver-1, helpdesk-agent--key-approver-2
#     The app has NO role on these, so it cannot read them. They expire in 90 days (rotate by running this again).
#   - get one when you need it (copied to your clipboard for 45 seconds):
#       bash scripts/app-key.sh --app helpdesk-agent --key agent
#
# Running this again makes NEW keys. The old keys stop working.
#
# Usage:
#   bash apps/helpdesk-agent/deploy.sh [path to secure-helpdesk-agent]   (default: the secure-helpdesk-agent folder next to this project)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
# shellcheck source=scripts/lib.sh
source "$ROOT/scripts/lib.sh"

APP="helpdesk-agent"
SOURCE="${1:-$(cd "$ROOT/.." && pwd)/secure-helpdesk-agent}"
[ -f "$SOURCE/Dockerfile" ] && [ -f "$SOURCE/scripts/selftest.py" ] || die "secure-helpdesk-agent not found at $SOURCE"
CONTEXT="$(cd "$SOURCE/.." && pwd)"
[ -f "$CONTEXT/.dockerignore" ] && [ -d "$CONTEXT/agent-guardrails" ] || die "expected agent-guardrails and .dockerignore next to $SOURCE"
require_tools openssl curl
use_portfolio_subscription

TMP_DIR="$(mktemp -d)"; chmod 700 "$TMP_DIR"
cleanup() { kv_close; rm -rf "$TMP_DIR"; }
trap cleanup EXIT INT TERM

make_key() { openssl rand -base64 32 | tr -d '=+/\n'; }
hash_key() { printf '%s' "$1" | sha256_hex; }

(umask 077
 make_key > "$TMP_DIR/key-agent"
 make_key > "$TMP_DIR/key-approver-1"
 make_key > "$TMP_DIR/key-approver-2"
 printf 'agent:%s,approver:%s,approver:%s' \
   "$(hash_key "$(cat "$TMP_DIR/key-agent")")" \
   "$(hash_key "$(cat "$TMP_DIR/key-approver-1")")" \
   "$(hash_key "$(cat "$TMP_DIR/key-approver-2")")" > "$TMP_DIR/hashes")

bash "$ROOT/scripts/app-deploy.sh" --app "$APP" --source "$SOURCE" --port 8000 \
  --context "$CONTEXT" --dockerfile "$(basename "$SOURCE")/Dockerfile" \
  --env APP_ENV=prod --env LLM_PROVIDER=mock \
  --secret "API_KEY_HASHES=@$TMP_DIR/hashes"

say "Storing the 3 API keys in Key Vault (not shown on screen)"
EXPIRES="$(date_in_days 90)"
kv_open_for_me
for k in agent approver-1 approver-2; do
  retry az keyvault secret set --vault-name "$KV" -n "$APP--key-$k" --file "$TMP_DIR/key-$k" --encoding utf-8 \
    --content-type "api-key" --expires "$EXPIRES" -o none
  info "stored $APP--key-$k (expires $EXPIRES)"
done
kv_close

say "Done. New keys are active; the old ones no longer work."
info "Test it:  bash scripts/app-test.sh --app $APP --key agent"
info "Get a key when you need one:  bash scripts/app-key.sh --app $APP --key agent"
