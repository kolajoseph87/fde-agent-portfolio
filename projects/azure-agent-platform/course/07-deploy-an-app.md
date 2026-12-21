# Lesson 07: Deploy an app on the platform

**Goal:** check one container app's settings in code, then deploy the helpdesk agent onto the platform.
**Lab file:** `labs/lab-07-app/start/containerapp.py`
**Time:** about 1.5 hours

## 1. Learn
`scripts/app-deploy.sh` deploys one app. In order, it:
1. checks the inputs (app name, folder with a Dockerfile, settings)
2. refuses any **plain** setting whose name looks secret (`KEY`, `TOKEN`, `PASSWORD`, `HASH`...). Those must use `--secret`
3. makes the app's identity `id-<app>` and gives it `AcrPull`
4. builds the image **in Azure** (`az acr build`), tagged with the git commit
5. opens the vault for your IP, stores each secret as `<app>--<name>`, gives one role per secret, closes the vault
6. creates or updates the app: internal ingress, HTTPS only, **min replicas 0**

The app's secrets are **Key Vault references**, not copies. The app reads the current value with its identity:
```text
api-key-hashes=keyvaultref:https://<vault>.vault.azure.net/secrets/helpdesk-agent--api-key-hashes/<version>,identityref:<identity id>
API_KEY_HASHES=secretref:api-key-hashes
```

The reference names the **exact version** of the secret. Container Apps keeps a copy of a "latest" secret for up to 30 minutes, so a new key could be ignored for that long. We found this the hard way: new keys were refused until the reference pointed at the new version. With a version in the address, every new value is a new address, and an update makes a new revision that loads it at once.

## 2. Build
**Part A: the lab.** Open `labs/lab-07-app/start/containerapp.py` and write `check_app` (APP-1 to APP-7). The docstring says where each setting lives in the JSON. Two traps:
- no ingress at all is fine (a worker app). A missing `external` value is not
- `minReplicas` not set means 0
```bash
python -m pytest labs/lab-07-app -q
```

**Part B: deploy the helpdesk agent.** The helpdesk agent is the folder next to this one, `projects/secure-helpdesk-agent`. You need the platform from Lesson 05.

Step 1. Get the newest code:
```bash
git pull --ff-only
```
Step 2. Run the wrapper. It makes 3 new API keys, gives the app only their hashes, and stores the keys themselves in Key Vault for you:
```bash
bash apps/helpdesk-agent/deploy.sh
```
It takes about 5 minutes (the image build is most of it).

Step 3. The keys are **never shown on screen**. They are in Key Vault as `helpdesk-agent--key-agent`, `--key-approver-1` and `--key-approver-2`, and expire in 90 days. The app has no role on them, so it cannot read them. When you need one, copy it to your clipboard for 60 seconds:
```bash
bash scripts/app-key.sh --app helpdesk-agent --key agent
```
Why not just print it? Anything printed ends up in terminal history, screen shares and copy-paste into chats. A key that is never shown cannot leak that way.

Step 4. Look at what was made:
```bash
az containerapp show -g rg-agent-platform -n helpdesk-agent --query "{ingress:properties.configuration.ingress.external, min:properties.template.scale.minReplicas, image:properties.template.containers[0].image}" -o table
```
You should see `False  0` and the image name.

## 3. Test
The app is off (min replicas 0), and it has no public address. Lesson 08 turns it on and tests it from inside. For now, prove it is not public:
```bash
curl -m 10 "https://$(az containerapp show -g rg-agent-platform -n helpdesk-agent --query properties.configuration.ingress.fqdn -o tsv)/health"
```
It must fail ("Could not resolve host" or a timeout). That is the goal.

## 4. Attack
Try to pass a secret as a plain setting:
```bash
bash scripts/app-deploy.sh --app test-app --source ../secure-helpdesk-agent --env OPENAI_API_KEY=sk-test
```
It stops with: `'OPENAI_API_KEY' looks like a secret. Use --secret OPENAI_API_KEY instead of --env.` Nothing is changed in Azure.

Try a bad app name:
```bash
bash scripts/app-deploy.sh --app "Test;rm" --source .
```
It stops at the first check.

## 5. Secure it
- **Why it works:** the script refuses unsafe input **before** it touches Azure, and every safe setting is fixed in the script (internal, HTTPS, min 0). You cannot forget them.
- **Secrets never sit on disk for long:** values go into a private temp folder (`chmod 700`) and are deleted by a trap.
- **Where it is weak:** a secret typed at the prompt is in memory while the script runs. And the image is built from your local folder: if that folder is changed by malware, the image is too. CI builds from GitHub are the next step (OIDC, no stored secrets).

## 6. FDE angle
A customer's first deploy is a moment of trust. Walk them through the 6 steps above before you run it, and show the result with the checker. "Here is every setting, and here is Azure confirming them" ends many long meetings early.

## 7. Quick check
1. What does `app-deploy.sh` do with a setting called `DB_PASSWORD` passed as `--env`?
2. What is a Key Vault reference, and why is it better than copying the value?
3. Why does the `curl` to the app's address fail?

<details><summary>Answers</summary>

1. It refuses it and stops before touching Azure. It must be passed with `--secret`.
2. The app setting points to the secret in Key Vault, and the app reads it with its identity. The value is not copied into the app's settings, and a new value in the vault is picked up without changing the app.
3. The environment is internal only. Its address exists only inside the VNet. From the internet it cannot be found or reached.
</details>
