# Changelog

## 0.4.0 (2026-12-21)
- `app-deploy.sh --context DIR --dockerfile PATH`: build from a parent folder, so an app can install a shared package from the same repo. The helpdesk wrapper builds from `projects/`, limited by the allow-list `projects/.dockerignore`.

## 0.3.1 (2026-12-20)
- Fix: secret references now point to the exact secret version, and an update with new secrets makes a new revision. Before, Container Apps could keep using the old value for up to 30 minutes, so new API keys were refused.

## 0.3.0 (2026-12-20)
- API keys are no longer printed. `apps/helpdesk-agent/deploy.sh` stores them in Key Vault (`<app>--key-<name>`, 90-day expiry, the app cannot read them). New `scripts/app-key.sh` copies one to the clipboard for 60 seconds; `app-test.sh --key agent` does it right before the test.

## 0.2.0 (2026-12-20)
- Fix: `platform-up.sh` could skip the Key Vault DNS zone group, so the vault name had no private address and apps failed with "Unable to get value using Managed identity". It now counts the zone group with `list` and proves the DNS record exists before it finishes.
- New check NET-9: the vault name points to its private endpoint (31 rules).

## 0.1.0 (2026-12-20)
- Shared private platform: `platform-up.sh` (internal-only Container Apps in a VNet, Basic registry, private Key Vault, Log Analytics, audit logs).
- Per-app deploy with its own identity, secrets and least-privilege roles: `app-deploy.sh`.
- On, test, off helper: `app-test.sh`. Remove one app: `app-remove.sh`. Delete all: `platform-down.sh`.
- Measure: `platform-check.sh` and the `agent_platform` checks (30 rules), with before and after compare.
- Course: 10 lessons and 9 labs, trainer guide.
- Helpdesk agent wrapper: `apps/helpdesk-agent/deploy.sh`.
