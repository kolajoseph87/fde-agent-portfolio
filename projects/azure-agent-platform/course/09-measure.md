# Lesson 09: Measure the platform

**Goal:** take a read-only snapshot of Azure and check all 31 rules in one command.
**Lab file:** `labs/lab-09-measure/start/report.py`
**Time:** about 1 hour

## 1. Learn
Saying "it is secure" is not enough. You need to **measure** it, the same way every time, so you can show it to others and see when it changes.

`scripts/platform-check.sh` does two things:
1. **Snapshot:** it asks Azure for the settings (read only: it changes nothing) and saves them as JSON files in `snapshots/<group>-<date>/`
2. **Check:** it runs `python -m agent_platform check` on that folder and saves `report.json`

```mermaid
flowchart LR
  AZ[(Azure)] -- az ... show / list --> S[snapshot folder<br/>JSON files]
  S --> C[agent_platform check<br/>31 rules]
  C --> R[report.json<br/>PASS / FAIL / RISK]
```

Why snapshot first? The checks are plain Python on plain files. You can test them without Azure (that is what every lab did), and you can keep old snapshots to compare (Lesson 10).

One rule matters a lot: **if a file is missing, that is a FAIL.** If we cannot see it, we cannot trust it.

## 2. Build
Open `labs/lab-09-measure/start/report.py`. You write:
- `load`: read a JSON file, return `None` if missing, empty or broken
- the apps part of `run_all`
- `score`: (number OK, total)

One security detail in `run_all`: the roles file is `roles/<app name>.json`, and the app name comes from Azure data. Only use it in a path if `valid_app_name(name)` says it is safe. Never build a file path from text you did not check.

## 3. Test
**The lab:**
```bash
python -m pytest labs/lab-09-measure -q
```
**In Azure:** measure your real platform.
```bash
source .venv/bin/activate
bash scripts/platform-check.sh --out snapshots/after
```
You should see `31 of 31 checks OK` (ACR-3 shows as RISK: that is the accepted risk).

## 4. Attack
Make a change by hand, as a tired engineer would, and see the checker catch it. Turn the helpdesk app on and "forget" it:
```bash
az containerapp update -g rg-agent-platform -n helpdesk-agent --min-replicas 1 -o none
bash scripts/platform-check.sh --out snapshots/drift
```
Rule APP-3 fails, and the command exits with code 1. Put it back:
```bash
az containerapp update -g rg-agent-platform -n helpdesk-agent --min-replicas 0 -o none
```
That change from the design is called **drift**. Finding drift is what the checker is for.

## 5. Secure it
- **Why it works:** the checker reads Azure's own data, not the script. If someone changes a setting in the portal, the checker still sees it.
- **Exit code 1 on failure:** so a scheduled job or CI can stop and alert.
- **Where it is weak:** it checks only the 31 rules it knows. It is a floor, not a ceiling. Microsoft Defender for Cloud and Azure Policy check many more. And a snapshot is a moment in time: run it often.
- **Snapshots hold resource IDs, not secrets.** They are still kept out of git (`.gitignore`).

## 6. FDE angle
This is the "measure first" idea from good security programs: decide the number, measure it, fix things, measure again. A customer CISO does not want to hear "we hardened it". They want "31 of 31 controls, checked today, here is the report".

## 7. Quick check
1. Why does a missing snapshot file count as a FAIL?
2. Why only use the app name in a file path after `valid_app_name`?
3. What is drift, and how do you find it?

<details><summary>Answers</summary>

1. If we cannot see a setting, we cannot know it is safe. Unknown must be treated as unsafe.
2. The name comes from outside data. A name like `../../secret` could make the code read a file it should not (path traversal).
3. Drift is when the real setup moves away from the design, often by hand changes. Run the checker on a schedule and compare with the last good report.
</details>
