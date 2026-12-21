# Lesson 02: Fixed names and a subscription guard

**Goal:** give every platform part a fixed name, and make the scripts refuse to run in the wrong subscription.
**Lab file:** `labs/lab-02-names/start/names.py`
**Time:** about 1 hour

## 1. Learn
The old scripts made random names on every run (`kv-helpdesk-9f3e21`). Random names caused copies: a second run could not find the first one, so it made more.

The platform uses **fixed names**:
| Part | Name |
| --- | --- |
| Resource group | `rg-agent-platform` |
| VNet | `vnet-agent-platform` |
| Environment | `cae-agent-platform` |
| Log Analytics | `law-agent-platform` |
| Registry | `acragentplat` + 6 characters |
| Key Vault | `kv-agentplat-` + 6 characters |

Registry and Key Vault names must be unique in **all of Azure**, so they get 6 extra characters. Those come from a hash of your subscription ID. Same subscription, same 6 characters, every time. So a re-run finds what is already there, and makes only what is missing.

The second idea is a **guard**. The scripts only run when the signed-in subscription is exactly `fde-agent-portfolio`. This is an **allow-list**: one name is allowed, everything else is denied. A block-list ("not my work subscription") fails the day someone adds a new subscription you did not think of.

Apps and secrets get rules too:
- App names: 3 to 24 lowercase letters, digits and single dashes. No `--`.
- A secret in Key Vault is named `<app>--<secret>`, like `helpdesk-agent--api-key-hashes`. Because app names cannot contain `--`, the first `--` always shows where the app name ends. Lesson 06 shows the attack this stops.

## 2. Build
Open `labs/lab-02-names/start/names.py` and fill in the TODOs:
```python
def platform_suffix(subscription_id: str) -> str:
    return hashlib.sha256(subscription_id.strip().lower().encode()).hexdigest()[:6]

def is_allowed_subscription(name: str) -> bool:
    return name == PORTFOLIO_SUBSCRIPTION

def valid_app_name(name: str) -> bool:
    return bool(APP_NAME_RE.fullmatch(name)) and "--" not in name

def looks_secret(env_var: str) -> bool:
    upper = env_var.upper()
    return any(word in upper for word in SECRET_WORDS)

def vault_secret_name(app: str, env_var: str) -> str:
    if not valid_app_name(app):
        raise ValueError("invalid app name")
    return f"{app}--{secret_slug(env_var)}"
```
Note `fullmatch`, not `match`: `match` would accept `good-name;rm -rf /` if the start looks fine.

Now look at the same rules in bash, in `scripts/lib.sh`: `platform_suffix`, `valid_app_name`, `looks_secret` and `use_portfolio_subscription`. The tests in `tests/test_scripts.py` check that bash and Python give the same answers.

## 3. Test
```bash
python -m pytest labs/lab-02-names -q
```
All tests should pass. See your own platform names (use your subscription ID from `az account show --query id -o tsv`, or the zero ID below):
```bash
python -m agent_platform names 00000000-0000-0000-0000-000000000000
```

## 4. Attack
1. Try names that should fail:
```bash
python -c "from agent_platform.names import valid_app_name as v; print([v(n) for n in ['Help', 'a--b', 'x;rm', 'ok-app']])"
```
Only `ok-app` is `True`.

2. Pretend you are signed in to the wrong subscription. This makes a fake `az` command that says "my-work-sub", and runs the guard:
```bash
mkdir -p /tmp/fakeaz
printf '#!/usr/bin/env bash\necho my-work-sub\n' > /tmp/fakeaz/az
chmod +x /tmp/fakeaz/az
PATH="/tmp/fakeaz:$PATH" bash -c 'source scripts/lib.sh; use_portfolio_subscription; echo SHOULD-NOT-PRINT'
```
You see `ERROR: the current subscription is 'my-work-sub'` and the script stops.

## 5. Secure it
- **Why it works:** the guard is the first thing every script does, and it never switches subscription on its own. It tells you, and stops.
- **Allow-list beats block-list:** you cannot forget to block a subscription you never heard of.
- **Where it is weak:** someone could name a work subscription `fde-agent-portfolio`. The real control is that your work account cannot see your personal subscription at all: use a separate Microsoft account with MFA.
- **Your own subscription name:** change `PORTFOLIO_SUBSCRIPTION` in both `scripts/lib.sh` and `src/agent_platform/names.py`. The tests tell you if you forget one.

## 6. FDE angle
At a customer, you will often have access to several subscriptions (dev, test, prod). Ask which one is yours for the work, and put that name in the guard on day one. "My scripts cannot touch production, here is the line that stops them" is a sentence security teams like to hear.

## 7. Quick check
1. Why do the registry and vault names end with 6 characters from a hash, and not random ones?
2. Why is an allow-list safer than a block-list for subscriptions?
3. Why are `--` not allowed in app names?

<details><summary>Answers</summary>

1. They must be unique in all of Azure, and the same on every run, so re-runs find what is there instead of making copies.
2. A block-list misses anything you did not think of. An allow-list denies everything except the one you chose.
3. `--` joins the app name to the secret name. If app names could contain it, two apps could produce the same secret name (Lesson 06).
</details>
