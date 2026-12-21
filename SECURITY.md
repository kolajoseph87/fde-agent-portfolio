# Security

## Report a problem
Please use GitHub's private vulnerability reporting: **Security → Report a vulnerability** on this repo. Do not open a public issue.

## What this repo is
A training and portfolio repo. It uses made-up data only. The Azure scripts run only in one named personal subscription.

## Rules every project here keeps
- No secrets in code, images, logs or command lines.
- Deny by default: tools, roles and network access are allowed on purpose, never by accident.
- Nothing deployed is reachable from the internet.
- CI checks every change. Actions are pinned by commit SHA and run with a read-only token.
