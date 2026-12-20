# Security policy

## Reporting a vulnerability
Please do not open a public issue. Use GitHub's "Report a vulnerability" (private advisory) on this repository. I aim to reply within 5 business days.

## Supported versions
The latest release only.

## How this project is checked
Every push runs tests (including attack tests), `mypy --strict`, Bandit, Semgrep, CodeQL and pip-audit. Dependabot keeps dependencies and actions up to date. See [docs/threat-model.md](docs/threat-model.md).
