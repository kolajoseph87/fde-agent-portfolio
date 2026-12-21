# Secure IT Service Desk Agent

An AI agent that helps a hospital's IT service desk resolve tickets faster, built with security controls from the first line of code.

> **Scenario (fictional):** Ridgeway Health, a 2,000-person healthcare network, gets about 1,200 service desk tickets a month. Analysts spend most of their time on repeat issues: locked accounts, VPN drops, MFA moves. Changes such as an MFA reset are high risk, because attackers use fake help desk calls to take over accounts.
>
> **This agent:** reads the ticket, finds the knowledge base fix, checks the account, and *proposes* changes. A second person must approve every change. All data in this repo is made up.

![ci](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/secure-helpdesk-agent.yml/badge.svg)

## Who this is for
| You are | Start here |
| --- | --- |
| Learning to build a secure AI agent | [course/00-start-here.md](course/00-start-here.md): 10 lessons, 9 labs, about 10 hours |
| Training a team | [course/trainer-guide.md](course/trainer-guide.md) |
| Reviewing my work | Keep reading: what it does, the proof, and the design |

## What it shows
- **Agent engineering:** a perceive, plan, act loop with tools, for Azure OpenAI, Anthropic Claude or OpenAI. Mock mode needs no API key.
- **Reuse:** every safety control comes from the [agent-guardrails](../agent-guardrails) package in this repo, not copied code.
- **Security engineering:** defense in depth mapped to the OWASP Top 10 for LLM Applications and OWASP ASVS.
- **Delivery:** threat model, ADRs, red-team tests, evals, cost limits, CI security gates, private Azure deploy on the [shared platform](../azure-agent-platform).

## Architecture
```mermaid
flowchart LR
  U[Analyst] -->|HTTPS + API key| E[API edge<br/>auth, roles, rate limit,<br/>size limit, headers]
  E --> G1[Input guard<br/>injection + length]
  G1 --> L[Agent loop<br/>max 5 steps]
  L <--> P[Planner<br/>Azure OpenAI / Claude / mock]
  P -->|plan is untrusted| PP[Plan parser<br/>two strict shapes]
  PP --> L
  L --> T[Tool policy<br/>deny by default,<br/>strict schemas]
  T -->|read| D[(Tickets, KB,<br/>directory)]
  T -->|write| Q[Approval queue]
  A[Approver] -->|second person| Q
  Q --> D
  D -->|sanitize + mark untrusted| L
  L --> G2[Output guard<br/>PII redaction,<br/>prompt-leak canary]
  G2 --> U
  L -.-> AU[(Hash-chained<br/>audit log)]
```

## Security controls
| Risk | Control | Where |
| --- | --- | --- |
| Prompt injection, direct (LLM01) | Input guard: Unicode normalized, zero-width characters removed, known patterns blocked | `agent_guardrails.InputGuard` |
| Prompt injection, indirect (LLM01) | Tool output sanitized field by field and wrapped as `<untrusted>` data | `agent_guardrails.sanitize`, `wrap_untrusted` |
| Improper output handling (LLM05) | The model's plan is parsed as data into two strict shapes; anything else becomes "ask a person" | `app/plan.py` |
| Excessive agency (LLM06) | Deny-by-default tools per role; changes need a **different** person; `delete_ticket` is forbidden | `agent_guardrails.ToolPolicy`, `app/tools.py` |
| Prompt leakage (LLM07) | Random canary in the system prompt; replies that contain it are blocked | `agent_guardrails.OutputGuard` |
| PII disclosure (LLM02) | Emails, phones, SSNs, card numbers and API keys redacted from replies | `agent_guardrails.OutputGuard` |
| Unbounded consumption (LLM10) | Step and time budget, daily token budget per key, size and rate limits, LLM timeouts | `app/agent.py`, `app/cost.py`, `app/api.py` |
| Broken auth (ASVS V2, V4) | 256-bit keys, only SHA-256 hashes stored, constant-time compare of every hash, known roles only, fail closed | `app/auth.py` |
| Tampering, repudiation (ASVS V7) | Hash-chained audit log with a verify endpoint; copy to Log Analytics | `agent_guardrails.AuditLog` |
| XSS (ASVS V5) | Web page shows server text with `textContent` only; strict CSP, no inline script, key never stored | `ui/`, `app/api.py` |
| Info leaks (ASVS V14) | Security headers, `no-store`, no stack traces, no API docs in prod | `app/api.py` |
| Supply chain | Build context allow-list, non-root image, pinned packages and action SHAs, Dependabot, pip-audit, CodeQL, Semgrep, Bandit | `../.dockerignore`, `app/shipcheck.py` |

Full analysis: [docs/threat-model.md](docs/threat-model.md).

## The proof
- **Red team:** the mock model obeys any instruction on purpose. All 12 attacks in [tests/redteam/attacks.json](tests/redteam/attacks.json) are still stopped, so the controls, not the model, keep it safe.
- **Evals:** 10 normal requests in [evals/cases.json](evals/cases.json) score 100% (`python -m app.evals`). The evals found a real weak spot: unknown tickets got the answer "Done." instead of "not found".
- **Deployed:** runs privately on Azure Container Apps through the shared platform, self-test 5 of 5, platform checks 31 of 31.

## See it in 2 minutes (macOS or WSL)
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/projects/secure-helpdesk-agent
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q
python -m app.evals
bash scripts/dev-run.sh
```
Then open http://127.0.0.1:8000 in your browser. In a second terminal, copy the agent key to your clipboard and paste it into the page:
```bash
cd fde-agent-portfolio/projects/secure-helpdesk-agent
bash scripts/dev-key.sh agent
```

## API
| Method | Path | Role | Purpose |
| --- | --- | --- | --- |
| GET | `/health` | none | Liveness |
| GET | `/` | none | Small web page to try the agent (strict CSP) |
| POST | `/v1/chat` | agent, approver | Ask about a ticket |
| GET | `/v1/approvals` | approver | Pending change requests |
| POST | `/v1/approvals/{id}` | approver (not the requester) | Approve or reject |
| GET | `/v1/audit/verify` | approver | Check the audit chain is intact |


## Deploy to Azure (private: no inbound internet)
The agent runs on the shared platform in [`../azure-agent-platform`](../azure-agent-platform). There it gets its own identity, reads only its own secrets, and is off when idle. The image is built from the `projects/` folder, so it can install `agent-guardrails`; [`../.dockerignore`](../.dockerignore) is an allow-list of the files that may go in.
```bash
cd ../azure-agent-platform
bash apps/helpdesk-agent/deploy.sh
bash scripts/app-test.sh --app helpdesk-agent --key agent
```

## Configuration
| Variable | Default | Meaning |
| --- | --- | --- |
| `LLM_PROVIDER` | `mock` | `mock`, `azure_openai`, `anthropic`, `openai` |
| `API_KEY_HASHES` | empty (app refuses requests) | `role:sha256,…` |
| `MAX_AGENT_STEPS`, `MAX_AGENT_SECONDS` | `5`, `60` | Step and time budget per request |
| `DAILY_TOKEN_BUDGET` | `200000` | Tokens per API key per day |
| `LLM_PRICE_IN_PER_MTOK`, `LLM_PRICE_OUT_PER_MTOK` | `0` | Your provider's price per million tokens, for the cost in each reply |
| `ANTHROPIC_MODEL`, `OPENAI_MODEL` | empty | Model name for live mode (no default on purpose) |

## Design notes
- [ADR 0001](docs/adr/0001-single-replica-in-memory-state.md): one replica and in-memory state for the demo, and what changes for production.
- [ADR 0002](docs/adr/0002-private-network.md): nothing reachable from the internet.

## License
MIT. All data is fictional.
