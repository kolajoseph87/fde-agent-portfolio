# ADR 0001: One replica with in-memory state (demo)

Status: accepted for the demo. Revisit before real use.

## Decision
Tickets, approvals and rate-limit counters live in memory. The Container App runs one replica (`--max-replicas 1`) and scales to zero when idle.

## Why
The data is made up and small. One replica keeps the demo cheap and simple, and keeps rate limits correct.

## Cost of this choice
State is lost on restart. It cannot scale out.

## When to change it (the metric)
When the agent connects to a real ticket system or needs more than one replica (sustained p95 latency over 2 s or CPU over 70%):
- tickets and approvals move to the real system of record, or managed PostgreSQL with row-level security;
- rate limits move to the API gateway (Azure API Management) or Redis;
- API keys are replaced by Entra ID sign-in.
