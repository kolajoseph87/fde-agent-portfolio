# Changelog

## 0.1.0 (2026-12-20)
- Shared private platform: `platform-up.sh` (internal-only Container Apps in a VNet, Basic registry, private Key Vault, Log Analytics, audit logs).
- Per-app deploy with its own identity, secrets and least-privilege roles: `app-deploy.sh`.
- On, test, off helper: `app-test.sh`. Remove one app: `app-remove.sh`. Delete all: `platform-down.sh`.
- Measure: `platform-check.sh` and the `agent_platform` checks (30 rules), with before and after compare.
- Course: 10 lessons and 9 labs, trainer guide.
- Helpdesk agent wrapper: `apps/helpdesk-agent/deploy.sh`.
