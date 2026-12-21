#!/usr/bin/env bash
# Put the secure-helpdesk-agent on the shared platform.
#
# It makes 3 new API keys (1 agent, 2 approvers), shows them ONCE, and stores only their
# SHA-256 hashes in Key Vault as the secret API_KEY_HASHES. Then it calls scripts/app-deploy.sh.
#
# Usage:
#   bash apps/helpdesk-agent/deploy.sh [path to secure-helpdesk-agent]   (default: the secure-helpdesk-agent folder next to this project)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
# shellcheck source=scripts/lib.sh
source "$ROOT/scripts/lib.sh"

SOURCE="${1:-$(cd "$ROOT/.." && pwd)/secure-helpdesk-agent}"
[ -f "$SOURCE/Dockerfile" ] && [ -f "$SOURCE/scripts/selftest.py" ] || die "secure-helpdesk-agent not found at $SOURCE"
require_tools openssl
use_portfolio_subscription

TMP_DIR="$(mktemp -d)"; chmod 700 "$TMP_DIR"
trap 'rm -rf "$TMP_DIR"' EXIT INT TERM

make_key() { openssl rand -base64 32 | tr -d '=+/\n'; }
hash_key() { printf '%s' "$1" | sha256_hex; }

AGENT_KEY="$(make_key)"; APPROVER1_KEY="$(make_key)"; APPROVER2_KEY="$(make_key)"
(umask 077; printf 'agent:%s,approver:%s,approver:%s' \
  "$(hash_key "$AGENT_KEY")" "$(hash_key "$APPROVER1_KEY")" "$(hash_key "$APPROVER2_KEY")" > "$TMP_DIR/hashes")

bash "$ROOT/scripts/app-deploy.sh" --app helpdesk-agent --source "$SOURCE" --port 8000 \
  --env APP_ENV=prod --env LLM_PROVIDER=mock \
  --secret "API_KEY_HASHES=@$TMP_DIR/hashes"

say "Your new API keys are shown ONCE. Save them in your password manager now. Never paste them into a chat:"
info "agent     : $AGENT_KEY"
info "approver 1: $APPROVER1_KEY"
info "approver 2: $APPROVER2_KEY"
unset AGENT_KEY APPROVER1_KEY APPROVER2_KEY
info "Test it (it asks for the agent key):  bash scripts/app-test.sh --app helpdesk-agent"
