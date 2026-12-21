# Security

## Report a problem
Please use GitHub's private vulnerability reporting: **Security → Report a vulnerability** on this repo. Do not open a public issue.

## What this repo is
A training and portfolio project. It uses made-up data only. The scripts run only in one named personal Azure subscription.

## Rules this repo keeps
- No secrets in code, images, logs or command lines.
- Nothing is reachable from the internet (see `docs/adr/0002-private-network.md`).
- Every app identity has only the roles it needs, on the one resource it needs.
- CI: tests, ShellCheck, ruff, mypy strict, Bandit, Semgrep, CodeQL, pip-audit, Dependabot. Actions are pinned by commit SHA.
