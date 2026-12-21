#!/usr/bin/env bash
# Make a random API key for a role and print its SHA-256 hash.
# Give the KEY to the user once. Store only the HASH in API_KEY_HASHES.
# Usage: bash scripts/new-api-key.sh agent|approver
set -euo pipefail
role="${1:?usage: new-api-key.sh agent|approver}"
case "$role" in agent|approver) ;; *) echo "role must be agent or approver" >&2; exit 1 ;; esac
key="$(openssl rand -base64 32 | tr -d '=+/\n')"
if command -v sha256sum >/dev/null; then hash="$(printf '%s' "$key" | sha256sum | cut -d' ' -f1)"
else hash="$(printf '%s' "$key" | shasum -a 256 | cut -d' ' -f1)"; fi
echo "KEY  (give to the user, shown once): $key"
echo "HASH (put in API_KEY_HASHES):        $role:$hash"
