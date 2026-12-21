# fde-agent-portfolio

**Secure AI agents, built the way a Forward Deployed Engineer would build them at a customer: working code, security from the first line, and proof that it holds.**

[![agent-guardrails](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/agent-guardrails.yml/badge.svg)](.github/workflows/agent-guardrails.yml)
[![secure-helpdesk-agent](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/secure-helpdesk-agent.yml/badge.svg)](.github/workflows/secure-helpdesk-agent.yml)
[![azure-agent-platform](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/azure-agent-platform.yml/badge.svg)](.github/workflows/azure-agent-platform.yml)
[![chapters](https://github.com/kolajoseph87/fde-agent-portfolio/actions/workflows/chapters.yml/badge.svg)](.github/workflows/chapters.yml)

Everything is in this one repo: the chapters that teach the ideas, and the projects that build them. All data is made up.

## Who this is for
| You are | Start here |
| --- | --- |
| Learning to build secure AI agents | [chapters/](chapters/): one folder per chapter, each with a "Secure it" and an "FDE angle" part |
| Training a team | Each project has a full course and a trainer guide (see below) |
| Reviewing my work | Keep reading: the projects, the proof, and how the repo is checked |

## What is inside
```text
fde-agent-portfolio/
├── chapters/                    17 chapters, one folder each
└── projects/
    ├── agent-guardrails/        safety controls inside an agent (Python package + 9-lesson course)
    ├── secure-helpdesk-agent/   a secure IT service desk agent for a fictional hospital (10-lesson course)
    └── azure-agent-platform/    the private Azure platform the agents run on (10-lesson course)
```

| Project | What it proves | Course |
| --- | --- | --- |
| [agent-guardrails](projects/agent-guardrails) | An agent can be tricked, but its tools, approvals and logs cannot: input and output guards, deny-by-default tool rules, human approval with separation of duties, hash-chained audit log | [9 lessons](projects/agent-guardrails/course/00-start-here.md) |
| [secure-helpdesk-agent](projects/secure-helpdesk-agent) | A real agent built on agent-guardrails: an API with keys, roles and limits, 12 red-team attacks stopped, 10 evals passing, a daily token budget, a safe web page, deployed privately in Azure | [10 lessons](projects/secure-helpdesk-agent/course/00-start-here.md) |
| [azure-agent-platform](projects/azure-agent-platform) | A shared Azure platform where nothing is reachable from the internet, each app reads only its own secrets, and a checker measures 31 rules | [10 lessons](projects/azure-agent-platform/course/00-start-here.md) |

## The proof
- **Red-team tests** use a fake model that obeys every instruction it reads. Every attack is still stopped, so the controls, not the model, keep it safe.
- **Before and after, measured on real Azure:** the old per-project deploy scored 28 of 30 platform checks (an app could read every secret in its vault; no vault audit logs). Building the platform for real also found a bug: the vault's private DNS record was missing. The script now proves the record exists, and a 31st check (NET-9) watches it.
- **CI on every change:** tests, lab answers, ruff, mypy strict, Bandit, Semgrep, ShellCheck, CodeQL, pip-audit, Dependabot. Actions pinned by commit SHA, read-only token. Each project has its own workflow, which runs only when that project changes.

## Try it in 2 minutes
```bash
git clone https://github.com/kolajoseph87/fde-agent-portfolio.git
cd fde-agent-portfolio/chapters/01-the-agent-loop
python3 secure_loop.py
```
Each project folder has its own setup steps in its README.

## Lesson tags
Each project's lessons are tagged with the project name in front, so you can see the code as it was at the end of any lesson:
```bash
git checkout agent-guardrails/lesson-04
git checkout main
```

## About
Built by **Kola Olatunde**, Cloud and Application Security Engineer. MIT license. Report a security problem privately: see [SECURITY.md](SECURITY.md).
