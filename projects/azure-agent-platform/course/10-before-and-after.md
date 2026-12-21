# Lesson 10: Prove it with before and after, then clean up

**Goal:** measure the old helpdesk deploy, compare it with the platform, and delete the old one.
**Lab file:** `labs/lab-10-before-after/start/compare.py`
**Time:** about 1 hour (plus 30 to 45 minutes of Azure deleting in the background)

## 1. Learn
Good security work follows three steps:
1. **Measure the baseline** (before)
2. **Make the change**
3. **Measure the same way again** (after), and show both

That turns "I think it is better" into "it went from 28 of 30 to 30 of 30, and here is what changed". The compare also catches **regressions**: things that were fine before and broke after.

| Group | Means |
| --- | --- |
| Fixed | failed before, OK after |
| Still failing | failed before and after |
| New failures | OK before, failed after: a regression. The command exits with code 1 |

## 2. Build
Open `labs/lab-10-before-after/start/compare.py` and write `compare`. It is set math:
```python
failed_before = {f.key for f in before if not f.ok}
failed_after = {f.key for f in after if not f.ok}
fixed = sorted(failed_before - failed_after)
```
`f.key` is `<subject>:<rule>`, like `helpdesk-agent:ROLE-4`, so the same rule on two apps counts twice.
```bash
python -m pytest labs/lab-10-before-after -q
```

## 3. Test
**Step 1. Measure the old deploy** (the baseline). It is still in `rg-helpdesk-agent-demo`:
```bash
source .venv/bin/activate
bash scripts/platform-check.sh --rg rg-helpdesk-agent-demo --out snapshots/before
```
Expect a few failures, for example ROLE-4 (the old app can read the whole vault) and LOG-2 (no vault audit logs).

**Step 2. Measure the platform** (you did this in Lesson 09; run it again so both are from today):
```bash
bash scripts/platform-check.sh --out snapshots/after
```
**Step 3. Compare:**
```bash
python -m agent_platform compare snapshots/before/report.json snapshots/after/report.json
```
Save this output. It is the proof for your README and your portfolio.

## 4. Attack
Try the compare the wrong way round (after, then before):
```bash
python -m agent_platform compare snapshots/after/report.json snapshots/before/report.json
echo "exit code: $?"
```
It reports new failures and exit code 1. That is what a regression looks like. A CI job can use exactly this to block a bad change.

## 5. Secure it
**Clean up the old deploy.** The helpdesk agent now lives on the platform, so the old resource group is only cost and risk (an old vault with a wide role).

Step 1. Look at what will be deleted:
```bash
az resource list -g rg-helpdesk-agent-demo --query "[].{name:name, type:type}" -o table
```
Step 2. Delete it. It runs in the background and takes 30 to 45 minutes:
```bash
az group delete -n rg-helpdesk-agent-demo --yes --no-wait
```
Step 3. Later, check it is gone. It says `false` when done:
```bash
az group exists -n rg-helpdesk-agent-demo
```
- **Why clean up is security:** old resources are not patched, not watched, and often have wider access. Attackers love forgotten things.
- **Where it is weak:** the old vault goes to the recycle bin (soft delete) for 90 days. That is normal and safe: nobody can read it without a role.

## 6. FDE angle
At the end of an engagement, hand over a before-and-after report, the ADRs and the threat model. That is the difference between "the consultant left" and "the consultant left us better, and here is the proof".

**What you can do next:**
- Write the platform in Bicep, so Azure shows a "what-if" before every change
- Deploy from GitHub Actions with OIDC (no stored secrets)
- Run `platform-check.sh` every week and compare with the last good report
- Add outbound filtering (NAT gateway or Azure Firewall with an allow-list)

## 7. Quick check
1. What are the three steps of "measure, change, measure"?
2. What is a regression, and how does the compare show it?
3. Why is deleting the old resource group a security task, not just a cost task?

<details><summary>Answers</summary>

1. Measure the baseline, make the change, measure the same way again and show both.
2. Something that was OK before and fails after. It is listed under "New failures" and the command exits with code 1.
3. Forgotten resources are not patched or watched and often have wider access (here: a vault-wide role). They are easy targets.
</details>
