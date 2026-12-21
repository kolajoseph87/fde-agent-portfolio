# Lesson 01: Why one shared platform

**Goal:** understand the problem this course solves, and the plan.
**Lab:** none
**Time:** about 30 minutes

## 1. Learn
Before this course, each agent project had its own deploy script. Each test built everything from zero:

```mermaid
flowchart LR
  A[Run deploy] --> B[New VNet, environment,<br/>registry, vault, endpoint, logs]
  B --> C[Test]
  C --> D[Delete it all<br/>30 to 45 minutes]
  D --> A
```

That has three problems:
| Problem | What happened |
| --- | --- |
| Slow | 15 minutes to build, 30 to 45 minutes to delete |
| Risky | A re-run left an extra copy behind. One old run left a **public** app behind |
| Copied code | Every project had its own copy of the network and vault code. A fix had to be made many times |

The fix is a **platform**: build the shared, private parts once. Then each app only adds what is its own.

```mermaid
flowchart TB
  subgraph Platform["rg-agent-platform (built once)"]
    VNET[VNet + subnets]
    ENV[Container Apps environment<br/>internal only]
    ACR[Registry<br/>no passwords]
    KV[Key Vault<br/>private endpoint]
    LAW[Log Analytics]
  end
  A1[helpdesk-agent<br/>own identity, own secrets] --> ENV
  A2[next agent<br/>own identity, own secrets] --> ENV
```

Platform teams at big companies call this a "landing zone". You are building a small one.

## 2. Build
Nothing to build yet. Read the two decisions:
- [docs/adr/0001-shared-platform.md](../docs/adr/0001-shared-platform.md): why one platform
- [docs/adr/0002-private-network.md](../docs/adr/0002-private-network.md): nothing reachable from the internet

An ADR (Architecture Decision Record) is a short note: the problem, what we chose, and what we gave up. Write one for every big choice. Customers and auditors love them.

## 3. Test
Run the checker on two made-up snapshots. "Before" looks like the old helpdesk deploy. "Platform" looks like the new design.
```bash
python -m agent_platform check examples/snapshot-before
python -m agent_platform check examples/snapshot-platform
```
The old one fails 2 checks. The new one passes all 30. By Lesson 10 you will know what each check means, and you will run them on real Azure.

## 4. Attack
Think like an attacker. In the old design, the helpdesk app's identity had "Key Vault Secrets User" on the **whole** vault. With one app per vault that is fine. On a shared vault, what could a hacked app do?

(Answer: read every other app's secrets. Lesson 06 fixes that.)

## 5. Secure it
- **Why it helps:** one place to build security, one place to check it. A fix is made once.
- **Where it is weak:** shared things have a shared blast radius. One mistake in the vault affects every app. So we limit each app to its own secrets and we measure it (Lesson 09).
- **Design rule:** share the plumbing (network, environment, logs). Never share identities or secrets.

## 6. FDE angle
Customers often start with "can we just deploy the agent?". Ask first: "Do you have a landing zone? Which VNet, which Key Vault, which logging?". Fitting into their platform is faster and safer than building a new one. When they have none, this repo is a small, explainable starting point.

## 7. Quick check
1. Name two problems with building and deleting a full stack for every test.
2. What should apps share on a platform, and what should they never share?
3. What is an ADR, and why write one?

<details><summary>Answers</summary>

1. It is slow (about an hour per test cycle), it can leave copies behind (even public ones), and the same code is copied into every project.
2. Share the plumbing: network, environment, registry, logs. Never share identities or secrets.
3. A short record of a decision: problem, choice, trade-offs. It explains "why" to the next engineer, the customer and the auditor.
</details>
