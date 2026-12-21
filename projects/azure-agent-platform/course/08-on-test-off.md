# Lesson 08: On, test, always off

**Goal:** test an app from inside Azure, and make sure it is always turned off again.
**Lab file:** `labs/lab-08-on-test-off/start/ontestoff.py`
**Time:** about 1 hour

## 1. Learn
Our apps run with **min replicas 0**: no copy runs when nobody uses them, so they cost almost nothing. But to test from inside (`az containerapp exec`), a copy must be running.

So `scripts/app-test.sh` does three things:
1. **On:** set min replicas to 1, and wait until a copy is running (up to 5 minutes)
2. **Test:** run the app's self-test inside the container
3. **Off:** set min replicas back to 0, **always**

"Always" is the important word. If the test fails, Azure errors, or you press Ctrl+C, the app must still be turned off. A forgotten running app is a slow money leak. In bash, a `trap` does this:
```bash
trap turn_off EXIT INT TERM
```
`EXIT` runs when the script ends for any reason. `INT` is Ctrl+C. `TERM` is a kill. And `turn_off` tries 3 times, then prints the exact command to run by hand.

In the lab you write the same logic in Python, where it is easy to test with a fake Azure.

## 2. Build
Open `labs/lab-08-on-test-off/start/ontestoff.py`.

First `scale_back`: call `scale(0)`; if it raises, try again, up to 3 tries.

Then `on_test_off`. The key is `try` and `finally`:
```python
status, code = "error", None
try:
    scale(1)
    if not wait_ready():
        status = "not-ready"
    else:
        code = run_test()
        status = "passed" if code == 0 else "failed"
except Exception:
    status = "error"
finally:
    back = scale_back(scale)
return TestRun(status, code, back)
```

## 3. Test
**The lab:**
```bash
python -m pytest labs/lab-08-on-test-off -q
```
**In Azure:** test the helpdesk agent. `--key agent` copies the stored agent key to your clipboard just before the test asks for it. Paste it with Cmd+V:
```bash
bash scripts/app-test.sh --app helpdesk-agent --key agent
```
You should see `5 of 5 checks passed`, and then `Off: helpdesk-agent is back to min replicas 0`.

Check that it is really off:
```bash
az containerapp show -g rg-agent-platform -n helpdesk-agent --query properties.template.scale.minReplicas -o tsv
```
It must say `0`.

## 4. Attack
Be the tired engineer. Start the test, and press **Ctrl+C** while it says "Waiting for a running copy":
```bash
bash scripts/app-test.sh --app helpdesk-agent --key agent
```
You still see `Off: helpdesk-agent is back to min replicas 0`. The trap did its job.

In the lab, the tests do the same with a fake app: a crashing test, a test that never gets ready, an Azure error while turning on, and Azure being busy while turning off.

## 5. Secure it
- **Why it works:** cleanup is tied to the script's exit, not to the happy path. This pattern is worth using everywhere: open the vault, then trap the close; start a VM, then trap the stop.
- **Where it is weak:** if your Mac loses power, no trap runs. That is why the checker has rule APP-3 (min replicas 0) and why the subscription has a budget alert. Defense in depth.
- **Testing from inside:** no public test URL is ever needed. The self-test also proves outbound internet works and that a prompt-injection attack is blocked.

## 6. FDE angle
Customers worry about cloud bills from "experiments". Show them: idle apps cost almost nothing, tests turn apps on for minutes, and a check plus a budget alert catch anything left on. Cost control is a security topic too (denial of wallet).

## 7. Quick check
1. Why must the app be turned on to run `az containerapp exec`?
2. What do `EXIT`, `INT` and `TERM` in the trap mean?
3. The trap cannot run if the laptop dies. What catches a forgotten app then?

<details><summary>Answers</summary>

1. `exec` opens a shell in a running copy. With min replicas 0 and no traffic, no copy is running.
2. EXIT: the script ends for any reason. INT: Ctrl+C. TERM: the script is killed.
3. Rule APP-3 in the checker (Lesson 09) and the budget alert on the subscription.
</details>
