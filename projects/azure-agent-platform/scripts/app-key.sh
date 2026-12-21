#!/usr/bin/env bash
# Copy one of an app's stored keys to your clipboard for 45 seconds. The key is never shown on screen.
#
# The key lives in Key Vault as <app>--key-<name>. The vault is closed to the internet, so this opens it
# for YOUR IP only, reads the key, and closes it again (a trap closes it even on errors or Ctrl+C).
# Every read is written to the Key Vault audit log.
#
# Usage:
#   bash scripts/app-key.sh --app helpdesk-agent --key agent
#   bash scripts/app-key.sh --app helpdesk-agent --key approver-1
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

APP=""; KEY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="${2:-}"; shift 2 ;;
    --key) KEY="${2:-}"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done
valid_app_name "$APP" || die "--app is missing or not a valid app name"
[[ "$KEY" =~ ^[a-z][a-z0-9-]{0,30}$ ]] || die "--key must be a short name like agent or approver-1"

require_tools az curl
use_portfolio_subscription
trap kv_close EXIT INT TERM
copy_key_to_clipboard "$APP" "$KEY"
