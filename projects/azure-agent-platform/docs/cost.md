# Cost

Rough monthly cost in USD, December 2026 list prices, US region. Prices change: check the [Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/).

| Part | When idle | Note |
| --- | --- | --- |
| Key Vault private endpoint | about 7 | Charged per hour, even when idle |
| Container registry (Basic) | about 5 | Includes 10 GB of images |
| Private DNS zone | about 0.50 | |
| Log Analytics | about 0 to 2 | Pay per GB of logs. Small when apps are off |
| Key Vault | under 0.10 | Pay per 10,000 operations |
| VNet, subnets | 0 | |
| Container Apps environment (workload profiles, Consumption) | 0 | You pay only while an app runs |
| Each app at min replicas 0 | about 0 | Wakes on a request. `app-test.sh` turns it on only for the test |
| **Total** | **about 13 to 15** | |

## Keep it low
- Leave every app at min replicas 0. `platform-check.sh` fails rule APP-3 if one is left on.
- The 25 USD budget alert in the subscription emails you at 50%, 80% and a forecast of 100%.
- Delete the old per-project resource groups (for example `rg-helpdesk-agent-demo`).
- Finished for months? `bash scripts/platform-down.sh` deletes everything. `platform-up.sh` builds it again in about 15 minutes.
