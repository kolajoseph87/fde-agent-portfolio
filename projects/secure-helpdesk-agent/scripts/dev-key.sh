#!/usr/bin/env bash
# Copy one local test key to the clipboard for 60 seconds. It is never printed.
# Usage: bash scripts/dev-key.sh agent | approver-1 | approver-2
set -euo pipefail
cd "$(dirname "$0")/.."
name="${1:?usage: dev-key.sh agent|approver-1|approver-2}"
[[ "$name" =~ ^(agent|approver-1|approver-2)$ ]] || { echo "unknown key name" >&2; exit 1; }
[ -f var/dev-keys.txt ] || { echo "no keys yet: run bash scripts/dev-run.sh first" >&2; exit 1; }
value="$(grep "^$name=" var/dev-keys.txt | cut -d= -f2-)"
if command -v pbcopy >/dev/null; then copy() { pbcopy; }; read_clip() { pbpaste; }
elif command -v wl-copy >/dev/null; then copy() { wl-copy; }; read_clip() { wl-paste; }
elif command -v xclip >/dev/null; then copy() { xclip -selection clipboard; }; read_clip() { xclip -selection clipboard -o; }
else echo "no clipboard tool found (pbcopy, wl-copy or xclip)" >&2; exit 1; fi
printf '%s' "$value" | copy
( sleep 60; [ "$(read_clip 2>/dev/null)" = "$value" ] && printf '' | copy ) >/dev/null 2>&1 &
echo "Copied the $name key to your clipboard. Paste it with Cmd+V. It is cleared in 60 seconds."
