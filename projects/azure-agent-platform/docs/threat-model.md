# Threat model

Scope: the shared platform in `rg-agent-platform`, the scripts that build it, and how apps run on it.
Method: STRIDE. Each threat has a control and a check that proves the control is there.

## What we protect
- App secrets in Key Vault (API key hashes, AI provider keys)
- Container images in the registry
- The apps themselves, and the data they handle (made-up data only in this portfolio)
- The subscription: cost, and who can change what

## Trust boundaries
1. The internet and the platform. Nothing crosses inbound (ADR 0002).
2. Your Mac and Azure. Only the Azure CLI, signed in with MFA, in the `fde-agent-portfolio` subscription.
3. App and app. Each app has its own identity and can read only its own secrets.

## STRIDE
| Threat | Example | Control | Check |
| --- | --- | --- | --- |
| **S**poofing | Someone pulls images with a shared password | Registry admin user off, Entra sign-in only | ACR-1, ACR-2, APP-5 |
| **S**poofing | Scripts run in the wrong (work) subscription | Allow-list: scripts stop unless the subscription is exactly `fde-agent-portfolio` | test `test_wrong_subscription_is_refused` |
| **T**ampering | Someone changes a secret or role by hand | RBAC vault, purge protection, platform-up re-applies settings | KV-1, KV-2, platform-check |
| **T**ampering | An app overwrites another app's secret (name trick: app `helpdesk` + `AGENT_KEY`) | `--` separator that app names cannot contain | ROLE-4, `test_secret_names_cannot_collide_between_apps` |
| **R**epudiation | Nobody knows who read a secret | Key Vault and registry audit logs to Log Analytics, 30 days | LOG-1, LOG-2 |
| **I**nformation disclosure | App reachable from the internet | Internal-only environment, internal ingress | NET-6, APP-1 |
| **D**enial of service | Vault name has no private DNS record, so apps cannot read secrets | platform-up proves the record exists | NET-9 |
| **I**nformation disclosure | API keys printed on screen end up in terminal history, screen shares or chats | Keys are stored in Key Vault (app has no role on them, 90-day expiry) and only ever copied to the clipboard for 60 seconds; every read is audited | `test_keys_are_never_printed`, LOG-2 |
| **R**epudiation / availability | Old secret value still used after a rotation (cached "latest" reference) | Versioned Key Vault references plus a new revision on every secret change | `test_secret_references_are_versioned` |
| **I**nformation disclosure | Key Vault left open after a deploy | Opened for your IP only, closed by a trap | KV-3, KV-4, `test_vault_opens_only_in_the_helper` |
| **I**nformation disclosure | Secret in a plain environment variable, or in `ps` output | Secrets only as Key Vault references; `--file`, never `--value` | APP-6, APP-7, `test_secrets_never_on_the_command_line` |
| **I**nformation disclosure | App reads another app's secrets | One "Key Vault Secrets User" role per secret | ROLE-4 |
| **D**enial of service (cost) | An app left running costs money | Min replicas 0; on-test-off always turns off; budget alert | APP-3, lab 08 |
| **E**levation of privilege | App identity can change Azure | Allow-list of 3 roles; no wide scopes | ROLE-1, ROLE-2, ROLE-3 |

## Known gaps (accepted or planned)
- Registry endpoint is public (Basic tier). Accepted risk, ADR 0002, shown as RISK (ACR-3).
- `AcrPull` covers the whole registry, so an app can pull other apps' images. Fine for one owner (ADR 0001).
- `platform-up.sh` passes the Log Analytics key on the command line once, when the environment is made. Only you can see your own processes, and it is not a data key.
- Your user has "Key Vault Secrets Officer" on the vault all the time. Better later: Privileged Identity Management (just-in-time).
- No outbound filtering yet (outbound is allowed on purpose). Later: Azure Firewall or NAT gateway with an allow-list.
