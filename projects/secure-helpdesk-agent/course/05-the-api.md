# Lesson 05: The API: keys, roles and the edge

**Goal:** decide who is calling, what they may do, and what they may send.
**Lab file:** `labs/lab-05-auth/start/auth.py` (you write `parse_key_hashes()` and `find_role()`)
**Time:** about 1 hour

## 1. Learn
Every request passes the **edge** (in `app/api.py`) before it reaches the agent:

| Check | Why |
| --- | --- |
| Rate limit per client IP | floods |
| Body size limit (8 KB) | huge requests that waste memory |
| API key, then role | who is it, and may they do this? |
| Rate limit per key | one key used too much |
| Strict request schema (`extra="forbid"`) | sneaking in fields like `"role": "admin"` |
| Security headers on every reply | browsers cache nothing, frame nothing, guess nothing |
| Generic errors | no stack traces for attackers |

**API keys, done right:**
- Store only the **SHA-256 hash** of each key (`API_KEY_HASHES="agent:<hash>,approver:<hash>"`). A leaked setting reveals no key.
- Compare with `hmac.compare_digest` (constant time), and compare against **every** stored hash. Stopping at the first match would make some keys answer faster than others.
- Accept only known roles. A typo like `aprover` is dropped, never trusted.
- **Fail closed:** no keys configured means every request is refused (503).

## 2. Build
Open `labs/lab-05-auth/start/auth.py`. Write `parse_key_hashes` and `find_role`. The core of `find_role`:
```python
digest = digest_of(token)
role = None
for stored, r in hashes.items():
    if hmac.compare_digest(stored, digest):
        role = r
return role
```
No `break`, no `return` inside the loop.

## 3. Test
```bash
python -m pytest labs/lab-05-auth -q
python -m pytest tests/test_api.py -q
```

## 4. Attack
Run the agent locally (it makes test keys and never prints them):
```bash
bash scripts/dev-run.sh
```
In a second terminal (in this folder, with `.venv` on), try to get in without a key, with a wrong key, and with an extra field:
```bash
curl -s -o /dev/null -w "%{http_code}\n" localhost:8000/v1/chat -H 'content-type: application/json' -d '{"message":"hi"}'
curl -s -o /dev/null -w "%{http_code}\n" localhost:8000/v1/chat -H "Authorization: Bearer wrong" -H 'content-type: application/json' -d '{"message":"hi"}'
curl -s -D - -o /dev/null localhost:8000/health
```
You should see `401`, `401`, and a list of security headers. Stop the server with Ctrl+C.

## 5. Secure it
- **Why it works:** the key never exists on the server, only its hash. Roles are checked on every endpoint with `need(...)`.
- **Separation of duties:** only `approver` may decide approvals, and never on their own request (from `ToolPolicy.decide`).
- **Where it is weak:** API keys are shared secrets with no expiry. For real users, put Entra ID sign-in (OIDC) in front, and keep keys only for machines.

## 6. FDE angle
Customers ask "how do users sign in?". The honest answer for a pilot is keys plus a private network; for production it is their identity provider. Say both, and show the roles table from `docs/threat-model.md`.

## 7. Quick check
1. Why store hashes and not the keys?
2. Why compare against every hash instead of stopping at the first match?
3. What does the app do if `API_KEY_HASHES` is empty?

<details><summary>Answers</summary>

1. If the setting leaks, nobody can use the hashes to call the API.
2. So the time taken does not depend on which key matched, and leaks nothing to an attacker.
3. It refuses every request with 503: fail closed.
</details>
