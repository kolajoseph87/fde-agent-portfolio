# Security policy

## Reporting a vulnerability
Please do not open a public issue. Use GitHub's "Report a vulnerability" (private advisory) on this repository. I aim to reply within 5 business days.

## What is in scope
The code in this repository. The demo uses only made-up data.

## Controls in this project
See [docs/threat-model.md](docs/threat-model.md). Every push runs tests, red-team attacks, Bandit, Semgrep, CodeQL and pip-audit. Dependabot keeps packages, actions and the base image up to date.
