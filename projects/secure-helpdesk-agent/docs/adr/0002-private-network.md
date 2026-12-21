# ADR 0002: No inbound internet access; outbound allowed

Status: accepted. Since 2026-12-20 the app runs on the shared platform in `../azure-agent-platform` (its ADR 0002 has the same rule). The stand-alone deploy script was removed.

## Decision
- The Container Apps environment runs in a VNet subnet and is internal-only. It has no public IP, and the app's ingress is internal.
- Outbound internet stays open, so the app can download packages and call AI model APIs.
- Key Vault has public network access turned off. The app reaches it through a private endpoint and a private DNS zone. The platform's deploy script allows the deployer's IP only while it stores the secrets, then removes it.
- The container registry stays on the Basic tier with a public endpoint, locked down: Entra ID sign-in only, admin user off, no anonymous pull.
- Testing happens from inside the app with `scripts/selftest.py`, run through `az containerapp exec`.

## Why
Nothing in this demo needs to be reached from the internet. Removing the public entry point removes a whole class of attacks: scanning, credential stuffing and DDoS.

## Cost of this choice
- People can't try the demo from a browser. To show it, run the self-test, or add a gateway later (Azure Front Door or API Management with Entra ID sign-in and a WAF).
- A private endpoint costs about 7 USD a month while it exists.
- One replica must stay running so `az containerapp exec` has something to connect to, so delete the resource group after testing.

## Not done yet (and when to do it)
- **Registry fully private:** needs the Premium tier (about 50 USD a month) plus a private endpoint. Do it when a real customer or real data is involved.
- **Deny outbound by default:** add a NAT gateway or Azure Firewall with an allow list of hosts (for example only the AI model API). Do it before real data is used. This is the "deny egress by default" practice for resilient infrastructure.
- **Log Analytics private link (AMPLS):** do it when logs could contain sensitive data.
