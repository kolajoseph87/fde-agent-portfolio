#!/usr/bin/env bash
# On, test, off: turn one app on, run its self-test inside the container, and ALWAYS turn it off again.
#
# Usage:
#   bash scripts/app-test.sh --app NAME [--key agent] [--command "python scripts/selftest.py"]
#
# --key NAME copies the stored key <app>--key-NAME to your clipboard just before the test,
# so you paste it at the prompt (Cmd+V). It is never shown on screen.
#
# Even if the test fails, you press Ctrl+C, or Azure errors, the trap sets min replicas back to 0.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
# shellcheck source=scripts/lib.sh
source "$HERE/lib.sh"

APP=""; KEY=""; COMMAND="python scripts/selftest.py"
while [ $# -gt 0 ]; do
  case "$1" in
    --app) APP="${2:-}"; shift 2 ;;
    --key) KEY="${2:-}"; shift 2 ;;
    --command) COMMAND="${2:-}"; shift 2 ;;
    *) die "unknown option: $1" ;;
  esac
done
valid_app_name "$APP" || die "--app is missing or not a valid app name"
if [ -n "$KEY" ]; then [[ "$KEY" =~ ^[a-z][a-z0-9-]{0,30}$ ]] || die "--key must be a short name like agent"; fi

require_tools az curl
use_portfolio_subscription
az containerapp show -g "$RG" -n "$APP" -o none 2>/dev/null || die "app $APP not found on the platform"

TURNED_ON=0
turn_off() {
  [ "$TURNED_ON" = "1" ] || return 0
  local n=0
  until az containerapp update -g "$RG" -n "$APP" --min-replicas 0 -o none; do
    n=$((n + 1))
    if [ "$n" -ge 3 ]; then
      printf '\nWARNING: could not turn %s off. Run this now:\n  az containerapp update -g %s -n %s --min-replicas 0\n' "$APP" "$RG" "$APP" >&2
      return 0
    fi
    sleep 10
  done
  TURNED_ON=0
  say "Off: $APP is back to min replicas 0"
}
cleanup() { kv_close; turn_off; }
trap cleanup EXIT INT TERM

say "On: min replicas 1"
TURNED_ON=1
az containerapp update -g "$RG" -n "$APP" --min-replicas 1 -o none

say "Waiting for a running copy (up to 5 minutes)"
running=0
for _ in $(seq 1 30); do
  running="$(az containerapp replica list -g "$RG" -n "$APP" \
    --query "length([?properties.runningState=='Running'])" -o tsv 2>/dev/null || echo 0)"
  [ "${running:-0}" -ge 1 ] && break
  sleep 10
done
[ "${running:-0}" -ge 1 ] || die "no running copy after 5 minutes. See the logs: az containerapp logs show -g $RG -n $APP --tail 50"

if [ -n "$KEY" ]; then copy_key_to_clipboard "$APP" "$KEY"; fi
say "Test: $COMMAND"
az containerapp exec -g "$RG" -n "$APP" --command "$COMMAND" || info "the test command returned an error"
