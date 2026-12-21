# azure-agent-platform

**A shared, private Azure platform for AI agents, built from scripts you can read, with a checker that proves it is secure. Also a 10-lesson course.**

![ci](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/azure-agent-platform.yml/badge.svg)

AI agents need somewhere safe to run: private network, secrets in a vault, no passwords, least privilege, logs. Building that again for every project is slow and risky. This repo builds it **once**, then each agent app plugs in with its own identity and its own secrets.

## Who this is for
| You are | Start here |
| --- | --- |
| Learning cloud security for AI agents | [course/00-start-here.md](course/00-start-here.md): 10 lessons, about 10 hours |
| Training a team | [course/trainer-guide.md](course/trainer-guide.md): schedule, check-ins, grading |
| Reviewing my work | Keep reading: what it does, the proof, and the design |

## What it gives you
| Need | How | Checked by rule |
| --- | --- | --- |
| Nothing reachable from the internet | Internal-only Container Apps environment in a VNet, internal ingress | NET-6, APP-1 |
| Outbound internet still works | Allowed on purpose (package downloads, AI APIs) | self-test |
| No passwords anywhere | Managed identities; registry admin user off | ACR-1, APP-4, APP-5 |
| Secrets locked away | Key Vault: RBAC, purge protection, public access off, private endpoint, private DNS | KV-1 to KV-5, NET-9 |
| An app reads only its own secrets | One identity per app, one role per secret (`<app>--<secret>`) | ROLE-4 |
| No admin rights for apps | Allow-list of 3 roles, no wide scopes | ROLE-1 to ROLE-3 |
| Low cost | Apps at min replicas 0; "on, test, off" helper | APP-3 |
| Audit trail | Vault and registry logs to Log Analytics, 30 days | LOG-1, LOG-2 |
| Never the wrong subscription | Scripts stop unless the subscription is on the allow-list | tests |

Idle cost: **about 13 to 15 USD a month** for the whole platform ([docs/cost.md](docs/cost.md)).

## How it fits together
```mermaid
flowchart TB
  I((Internet)) -. no inbound .-> ENV
  subgraph RG["rg-agent-platform"]
    subgraph VNET["VNet 10.60.0.0/24"]
      subgraph S1["snet-apps /27"]
        ENV[Container Apps environment<br/>internal only]
        A1[helpdesk-agent<br/>id-helpdesk-agent]
        A2[next agent<br/>id-next-agent]
      end
      subgraph S2["snet-private-endpoints /28"]
        PE[Private endpoint]
      end
    end
    KV[Key Vault<br/>public access off]
    ACR[Registry<br/>Entra only]
    LAW[Log Analytics]
  end
  A1 -- own secrets only --> PE --> KV
  A1 -- AcrPull --> ACR
  KV -. audit .-> LAW
  ENV -- outbound OK --> I
```

## The proof: before and after
Measured with `scripts/platform-check.sh`. Here on the made-up examples in `examples/`:
```text
Before: 29 of 31 OK       (old per-project deploy)
After:  31 of 31 OK       (on the platform)

Fixed (2):
  + helpdesk-agent:ROLE-4   the app could read every secret in the vault
  + platform:LOG-2          no audit log of secret reads
```
ACR-3 shows as **RISK**: the Basic registry keeps a public endpoint (Entra sign-in only). It is an accepted risk with the reason written down in [ADR 0002](docs/adr/0002-private-network.md).

## See it in 2 minutes (no Azure needed)
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/projects/azure-agent-platform
python3 -m venv .venv
source .venv/bin/activate
pip install -e . -r requirements-dev.txt
python -m agent_platform check examples/snapshot-platform
python -m pytest -q
LAB_SOLUTION=1 python -m pytest labs -q
```

## Use it in Azure
```bash
bash scripts/platform-up.sh
bash apps/helpdesk-agent/deploy.sh
bash scripts/app-test.sh --app helpdesk-agent --key agent
bash scripts/platform-check.sh
```
| Script | What it does |
| --- | --- |
| `scripts/platform-up.sh` | Builds the platform once. Safe to re-run: makes only what is missing, puts security settings back |
| `scripts/app-deploy.sh` | Deploys or updates one app: identity, image build, secrets, roles, internal app at min replicas 0 |
| `scripts/app-test.sh` | On, test, off: runs the app's self-test inside the container, always turns it off again |
| `scripts/app-key.sh` | Copies one of an app's stored keys to your clipboard for 60 seconds. Keys are never shown on screen |
| `scripts/platform-check.sh` | Read-only snapshot and 31 checks. `--rg` checks any resource group |
| `scripts/app-remove.sh` | Removes one app, its roles, secrets and identity |
| `scripts/platform-down.sh` | Deletes everything (30 to 45 minutes) |

## Design and security
- [ADR 0001: one shared platform](docs/adr/0001-shared-platform.md)
- [ADR 0002: nothing reachable from the internet](docs/adr/0002-private-network.md)
- [Threat model (STRIDE)](docs/threat-model.md): every threat has a control and a check
- [Cost](docs/cost.md)
- CI: tests (checks, bash rules, attack cases), lab answers, ShellCheck, ruff, mypy strict, Bandit, Semgrep, CodeQL, pip-audit, Dependabot. Actions pinned by commit SHA, read-only token
- The `agent_platform` package has **no dependencies**: standard library only

## Part of the [fde-agent-portfolio](../../README.md)
| Repo | What |
| --- | --- |
| [agent-guardrails](../agent-guardrails) | Security controls inside an AI agent (input guard, tool rules, approvals, audit log) |
| [secure-helpdesk-agent](../secure-helpdesk-agent) | A secure IT service desk agent for a fictional hospital. Runs on this platform |
| **azure-agent-platform** | Where the agents run, safely |

All data is made up. License: MIT.
