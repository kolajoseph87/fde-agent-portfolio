# Lesson 06: One identity per app, one role per secret

**Goal:** give each app only the access it needs, on the one thing it needs, and prove it.
**Lab file:** `labs/lab-06-roles/start/roles.py`
**Time:** about 1 hour

## 1. Learn
Each app gets its own **user-assigned managed identity**, `id-<app>`. A managed identity is an account for an app with no password: Azure gives it tokens. "User-assigned" means it is its own resource, so it stays the same when the app is updated.

Each identity gets roles. A **role** = what it can do + where (the **scope**). The platform allows only three roles for apps:

| Role | Scope | Lets the app |
| --- | --- | --- |
| `AcrPull` | the platform registry | pull images |
| `Key Vault Secrets User` | **one secret**: `<vault>/secrets/<app>--<name>` | read that one secret |
| `Cognitive Services OpenAI User` | one Azure OpenAI resource | call the model (keyless) |

The old helpdesk deploy gave "Key Vault Secrets User" on the **whole vault**. With one app per vault, fine. On a shared vault, that app could read **every** app's secrets. So `app-deploy.sh` gives one role per secret:
```bash
grant "$ID_PRINCIPAL" ServicePrincipal "Key Vault Secrets User" "$KV_ID/secrets/$kv_name"
```

## 2. Build
Open `labs/lab-06-roles/start/roles.py` and write `check_app_roles` (ROLE-1 to ROLE-5). Start like this:
```python
names = [str(a.get("roleDefinitionName", "")) for a in assignments]
scopes = [str(a.get("scope", "")) for a in assignments]
broad = sorted({n for n in names if n in BROAD_ROLES})
not_allowed = sorted({n for n in names if n not in ALLOWED_ROLES})
wide = [s for s in scopes if _WIDE_SCOPE.match(s)]
own_prefix = f"{vault_id}/secrets/{app}--".lower()
```
ROLE-4: every "Key Vault Secrets User" scope must start with `own_prefix`. ROLE-5: there is an `AcrPull`, and its scope is the platform registry. Compare in lowercase: Azure is not consistent with upper and lower case in IDs.

## 3. Test
```bash
python -m pytest labs/lab-06-roles -q
```

## 4. Attack
**The prefix trick.** Imagine the secret name was `<app>-<secret>` with one dash. An attacker who can deploy an app called `helpdesk` asks for a secret called `AGENT_API_KEY_HASHES`. Its name would be `helpdesk-agent-api-key-hashes`: the **same** name as the real helpdesk agent's secret. The deploy would overwrite it, and give the attacker's app read access to it.

With `--`, the names are `helpdesk--agent-api-key-hashes` and `helpdesk-agent--api-key-hashes`. Different. And because app names cannot contain `--`, no app name can fake it. Check it:
```bash
python -c "from agent_platform.names import vault_secret_name as v; print(v('helpdesk', 'AGENT_API_KEY_HASHES')); print(v('helpdesk-agent', 'API_KEY_HASHES'))"
```
The test `test_prefix_trick` checks the role side: app `helpdesk` holding a role on `helpdesk-agent--...` fails ROLE-4.

## 5. Secure it
- **Why it works:** if one app is hacked, the attacker gets only that app's own secrets, and can change nothing in Azure.
- **Deny by default:** ROLE-2 fails any role that is not on the allow-list, even a "harmless" `Reader`. Reader on a subscription shows every resource name: that is a map for an attacker.
- **Where it is weak:** `AcrPull` covers the whole registry (Lesson 04). And role checks only show what exists now. Run them often (Lesson 09).

## 6. FDE angle
Every customer security team asks for an "access matrix". Give them one table: identity, role, scope, why. Then show the checker passing ROLE-1 to ROLE-5 on their subscription. Proof beats promises.

## 7. Quick check
1. Why a user-assigned identity, and not a password in a setting?
2. Why is "Key Vault Secrets User" on the whole vault a problem on a shared platform?
3. How does `--` stop the prefix trick?

<details><summary>Answers</summary>

1. There is no password to leak or rotate. Azure gives the app short-lived tokens. User-assigned stays the same across updates.
2. Every app could read every other app's secrets. One hacked app would expose all of them.
3. App names cannot contain `--`, so the first `--` in a secret name always marks the end of the app name. Two apps can never make the same secret name.
</details>
