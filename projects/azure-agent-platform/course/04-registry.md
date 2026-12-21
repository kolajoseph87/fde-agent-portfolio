# Lesson 04: A container registry without passwords

**Goal:** store app images safely, and learn how to write down a risk you accept.
**Lab file:** `labs/lab-04-registry/start/registry.py`
**Time:** about 45 minutes

## 1. Learn
A **container registry** stores app images. Our apps pull their image from it when they start.

A registry can have an **admin user**: one shared username and password. Shared passwords leak, get pasted into chats and never get changed. So:
- admin user **off**
- anonymous pull **off**
- apps pull with their own **managed identity** and the `AcrPull` role (Lesson 06)

From `platform-up.sh`:
```bash
az acr create -g "$RG" -n "$ACR" -l "$LOCATION" --sku Basic --admin-enabled false
az acr update -n "$ACR" --admin-enabled false
```
The second line runs every time. If someone turns the admin user on by hand, the next run turns it off again.

**The hard part:** a fully private registry needs the **Premium** tier (about 50 USD a month). That is more than the rest of the platform together. So we use Basic, which keeps a public endpoint, but nobody can use it without an Entra identity.

This is an **accepted risk**: we know about it, we wrote down why (ADR 0002), and the checker shows it as `RISK`, not `PASS`. Hiding a risk is bad. Writing it down is good security.

## 2. Build
Open `labs/lab-04-registry/start/registry.py` and write `check_registry`:
```python
sku = str((acr.get("sku") or {}).get("name", ""))
public = str(acr.get("publicNetworkAccess", "Enabled"))
out = [
    result(AREA, "ACR-1", "Admin user (shared password) is off", acr.get("adminUserEnabled") is False),
    result(AREA, "ACR-2", "Anonymous pull is off", acr.get("anonymousPullEnabled") is not True),
]
```
Then ACR-3: `Disabled` is a pass. Basic is `Finding(AREA, "ACR-3", "Registry is private", "accepted", "...")`. Standard or Premium that is still public is a fail: it **could** be private, so it must be.

## 3. Test
```bash
python -m pytest labs/lab-04-registry -q
```

## 4. Attack
- Admin user on: anyone with the password can push a bad image, and every app pulls it next time. That is a **supply chain** attack.
- Upgrade to Premium but forget to turn public access off: the accepted risk is no longer true, so the check fails.
- Delete `adminUserEnabled` from the JSON: it must fail, because "missing" is not "off".

## 5. Secure it
- **Why it works:** no shared password exists, so none can leak. Every pull is tied to an identity and logged (login events go to Log Analytics).
- **Where it is weak:** `AcrPull` on the registry lets an app pull **any** image in it, not just its own. Fine for one owner. For many teams, use repository permissions or one registry per team.
- **Next level:** sign images and pin them by digest, so a changed image is refused.

## 6. FDE angle
Customers ask "why not Premium?". Give the numbers and the ADR: "Premium makes it private for about 50 USD a month. Today the endpoint needs Entra sign-in and logs every login. We move to Premium when real data is involved." A clear trade-off, written down, builds trust.

## 7. Quick check
1. Why turn the admin user off?
2. What is an accepted risk, and how does the checker show it?
3. Why does a Premium registry with public access fail, while Basic is only RISK?

<details><summary>Answers</summary>

1. It is one shared password. It can leak, and it is not tied to a person or app.
2. A known gap that we chose to keep, with the reason written down. The checker shows `RISK`.
3. Premium can be made private, so leaving it public is a mistake. Basic cannot, so it is a choice.
</details>
