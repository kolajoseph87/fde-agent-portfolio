#!/usr/bin/env bash
# Run the agent on your own computer in mock mode (no AI account needed).
#
# It makes 3 test keys (agent, approver-1, approver-2) the first time and saves them in
# var/dev-keys.txt, readable only by you (chmod 600). The keys are never printed.
# Copy one to the clipboard when you need it:
#     bash scripts/dev-key.sh agent
# Then open http://127.0.0.1:8000 and paste it.
#
# Run from the secure-helpdesk-agent folder, with the virtual environment on.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p var && chmod 700 var
KEYS="var/dev-keys.txt"

make_key() { openssl rand -base64 32 | tr -d '=+/\n'; }
hash_key() { if command -v sha256sum >/dev/null; then printf '%s' "$1" | sha256sum | cut -d' ' -f1; else printf '%s' "$1" | shasum -a 256 | cut -d' ' -f1; fi; }

if [ ! -f "$KEYS" ]; then
  (umask 077; printf 'agent=%s\napprover-1=%s\napprover-2=%s\n' "$(make_key)" "$(make_key)" "$(make_key)" > "$KEYS")
  echo "Made 3 test keys in $KEYS (only you can read it)."
fi

HASHES=""
while IFS='=' read -r name key; do
  role="agent"; [[ "$name" == approver* ]] && role="approver"
  HASHES="${HASHES:+$HASHES,}$role:$(hash_key "$key")"
done < "$KEYS"

export APP_ENV=dev LLM_PROVIDER=mock AUDIT_PATH=var/audit.jsonl API_KEY_HASHES="$HASHES"
echo "Starting on http://127.0.0.1:8000  (Ctrl+C to stop). Get a key: bash scripts/dev-key.sh agent"
exec uvicorn app.api:app --host 127.0.0.1 --port 8000 --no-server-header
