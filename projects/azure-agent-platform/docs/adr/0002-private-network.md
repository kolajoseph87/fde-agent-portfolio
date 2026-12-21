# ADR 0002: Nothing reachable from the internet, outbound allowed

Status: accepted (2026-12-20). The same rule as ADR 0002 in `secure-helpdesk-agent`.

## Rule
- Nothing on the platform can be reached from the internet.
- Apps may reach out to the internet (package downloads, AI model APIs).

## How
| Part | Setting |
| --- | --- |
| Container Apps environment | In our VNet (`snet-apps`, /27, delegated), internal only: no public IP |
| Each app | Internal ingress, HTTPS only, min replicas 0 |
| Key Vault | Public network access off. Reached through a private endpoint and the private DNS zone `privatelink.vaultcore.azure.net`. Your own IP is allowed only while a script writes secrets, then it is closed again (a trap closes it even on errors) |
| Container registry | Basic tier: public endpoint stays on, but admin user off, no anonymous pull, Entra sign-in only. **Accepted risk** (shown as RISK, rule ACR-3) |
| Testing | `az containerapp exec` runs the self-test inside the container. No public URL is needed |

## Accepted risk: the registry endpoint
A private registry needs the Premium tier (about 50 USD a month). That is more than the rest of the platform together. The risk is low: nobody can push or pull without an Entra identity with the right role, and login events go to Log Analytics.

Revisit when: a real customer's data or code is in the registry, or the budget allows Premium.
