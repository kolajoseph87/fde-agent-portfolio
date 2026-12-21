# ADR 0001: One shared platform for all agent apps

Status: accepted (2026-12-20)

## Problem
Each project had its own deploy script. Each run built a full private stack: VNet, Container Apps environment, registry, Key Vault, private endpoint, Log Analytics. Then we deleted it.

- A test took about 15 minutes to build and 30 to 45 minutes to delete (a VNet-integrated Container Apps environment is slow to delete).
- A re-run could leave a second copy behind. One early run left a public app behind.
- Every project had its own copy of the same network and vault code, so a fix had to be made many times.

## Decision
Build the private parts ONCE, with fixed names, in `rg-agent-platform`:
VNet, internal-only Container Apps environment (workload profiles), Basic registry, private Key Vault (private endpoint and private DNS), Log Analytics.

Each app then gets only what is its own:
- its own user-assigned managed identity (`id-<app>`)
- its own secrets (`<app>--<secret>`)
- one role per resource it needs, never more
- internal ingress, min replicas 0

An "on, test, off" helper turns an app on (min replicas 1), runs its self-test inside the container, and always turns it off again.

## Results
- Deploy or update an app: a few minutes. No 45-minute delete.
- Idle cost: about 13 to 15 USD a month for the whole platform (see [cost.md](../cost.md)).
- One place to fix and check security: `scripts/platform-check.sh` measures it.

## Trade-offs
- **Shared blast radius.** All apps share one VNet, one environment and one vault. We limit this with one identity per app and one role per secret (an app cannot read another app's secrets), and the checks prove it (ROLE-4).
- **One registry.** `AcrPull` on the registry lets an app pull any image in it. Fine for one owner. For many teams, use repository-scoped permissions or one registry per team.
- **Long-lived.** The platform stays up. The budget alert (25 USD a month) and min replicas 0 keep cost low.

## Later
Write the platform in Bicep, so Azure can show a "what-if" before any change.
