# Changelog

## 2.0.0 (2026-12-21)
- Uses the `agent-guardrails` package for the input and output guards, untrusted-data handling, tool policy, approvals, step budget, rate limiter and audit log. The copied modules `app/guards.py` and `app/audit.py` are gone.
- New: `app/plan.py` (the model's plan is parsed as untrusted data), `app/auth.py` (key hashes, constant-time, known roles), `app/cost.py` (token usage, cost, daily token budget per key), `app/evals.py` with `evals/cases.json`, `app/redteam.py` judge (12 attacks), `app/shipcheck.py`, and a small web page in `ui/` with a strict CSP.
- Approval decisions now return `"status": "ok"` (from `ToolPolicy.decide`) instead of `"executed"`.
- Deploys only through the shared platform (`../azure-agent-platform`). The image is built from `projects/` with the allow-list `projects/.dockerignore`. The stand-alone `deploy/` script and `scripts/new-api-key.sh` (which printed keys) are removed; `scripts/dev-run.sh` and `scripts/dev-key.sh` keep local keys in a private file.
- Course: 10 lessons, 9 labs, trainer guide.

## 1.0.0 (2026-12-20)
- First version: guarded agent loop, tool policy with human approval, audit chain, red-team tests, CI security gates, Azure Container Apps deploy.
