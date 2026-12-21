# Lesson 05: A private Key Vault, then build the platform

**Goal:** lock the vault, reach it only through a private endpoint, and build the whole platform in Azure.
**Lab file:** `labs/lab-05-keyvault/start/keyvault.py`
**Time:** about 1.5 hours (about 15 minutes of it is Azure working)

## 1. Learn
Key Vault holds every app's secrets. Our settings:

| Setting | Why |
| --- | --- |
| RBAC mode (`--enable-rbac-authorization true`) | Access uses normal Azure roles, so we can give a role on **one secret** (Lesson 06) |
| Purge protection | A deleted secret or vault can be recovered for 90 days. No one can destroy it at once |
| Public network access **off** | No internet path to the vault |
| Firewall: default **Deny**, bypass **None** | Even if public access is turned on, nothing gets in unless listed |
| Private endpoint in `snet-private-endpoints` | Apps reach the vault on a private IP inside the VNet |
| Private DNS zone `privatelink.vaultcore.azure.net` | Inside the VNet, the vault's name points to that private IP |
| Audit logs to Log Analytics | Every secret read is recorded for 30 days |

**How do you write secrets if the vault is closed?** A script opens it for **your IP only**, writes, and closes it again. The close is in a `trap`, so it runs even if the script fails or you press Ctrl+C. From `scripts/lib.sh`:
```bash
kv_open_for_me
trap kv_close EXIT INT TERM
```
Secrets are written from a file (`--file`), never with `--value`, because command line values show up in `ps`.

## 2. Build
**Part A: the lab.** Open `labs/lab-05-keyvault/start/keyvault.py` and write `check_keyvault` (KV-1 to KV-5):
```python
p = kv.get("properties") or {}
acls = p.get("networkAcls") or {}
ip_rules = [str(r.get("value", "")) for r in acls.get("ipRules") or []]
approved = [c for c in p.get("privateEndpointConnections") or []
            if ((c.get("privateLinkServiceConnectionState") or {}).get("status")) == "Approved"]
```
Then one `result(...)` per rule. KV-4 needs **both**: default action `Deny` and no IP rules left open.

Test it:
```bash
python -m pytest labs/lab-05-keyvault -q
```

**Part B: build the platform in Azure.** Now you know every part, so build it.

Step 1. Sign in and pick the portfolio subscription:
```bash
az login
az account set --subscription fde-agent-portfolio
az account show --query "{name:name, id:id}" -o table
```
Step 2. Read the script before you run it. It is short:
```bash
less scripts/platform-up.sh
```
Press `q` to leave.

Step 3. Run it. Type `yes` when asked. It takes about 10 to 15 minutes.
```bash
bash scripts/platform-up.sh
```
Step 4. Run it **again**. It should finish fast and make nothing new. That proves it is safe to re-run:
```bash
bash scripts/platform-up.sh
```

## 3. Test
Check the vault from Azure's side:
```bash
az keyvault show -n "$(az keyvault list -g rg-agent-platform --query '[0].name' -o tsv)" --query "properties.{rbac:enableRbacAuthorization, purge:enablePurgeProtection, public:publicNetworkAccess, firewall:networkAcls.defaultAction}" -o table
```
You should see `True  True  Disabled  Deny`.

## 4. Attack
Try to read the vault from your Mac. It must fail, because you are on the internet:
```bash
az keyvault secret list --vault-name "$(az keyvault list -g rg-agent-platform --query '[0].name' -o tsv)"
```
You get an error like "Public network access is disabled". Good: even **you**, with the Secrets Officer role, cannot get in from outside. A stolen laptop token does not help an attacker either.

## 5. Secure it
- **Why it works:** two locks. Network (no public path) and identity (a role per secret). An attacker needs both.
- **The open window:** while `app-deploy.sh` writes secrets, your IP is allowed for about a minute. The trap closes it. Lesson 09's check (KV-3, KV-4) proves it is closed afterwards.
- **Where it is weak:** your user keeps "Key Vault Secrets Officer" all the time. Better: Privileged Identity Management (just-in-time access, needs Entra ID P2).
- **Re-runs:** `platform-up.sh` sets the vault settings again on every run, so a manual change gets put back.
- **A real bug from building this course:** on the first real run, the private DNS record for the vault was never made. Inside the VNet the vault's name had no address, so the first app deploy failed with "Unable to get value using Managed identity". The role was fine; the app simply could not find the vault. Two lessons: check DNS first when a private endpoint "does not work", and make the script **prove** the result (it now stops if the record is missing). Rule NET-9 checks it too.

## 6. FDE angle
"Where are the secrets, who can read them, and how would you know?" is the first question in a security review. Your answer: "In a private Key Vault, readable only by each app's own identity, one secret at a time, and every read is in Log Analytics." Then show rules KV-1 to KV-5 passing.

## 7. Quick check
1. The vault's public access is off. How do apps reach it?
2. Why use `--file` and not `--value` to store a secret?
3. What makes sure the vault is closed again if `app-deploy.sh` crashes?

<details><summary>Answers</summary>

1. Through the private endpoint in `snet-private-endpoints`. The private DNS zone points the vault's name to its private IP.
2. Values on the command line can be seen in the process list (`ps`) and in shell history.
3. The `trap ... EXIT INT TERM` that calls `kv_close`. It runs when the script ends for any reason.
</details>
