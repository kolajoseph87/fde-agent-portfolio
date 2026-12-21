# Lesson 07: Evals: is it good, not just safe?

**Goal:** measure whether the agent does the job, and catch it getting worse.
**Lab file:** `labs/lab-07-evals/start/evals.py` (you write `score_case()` and `pass_rate()`)
**Time:** about 1 hour

## 1. Learn
An agent that blocks everything is safe and useless. **Evals** check that normal work gets done. Each case in `evals/cases.json` says:
- the message, and the role sending it
- the tools the agent should use, in order
- words that must be in the answer
- whether it should be blocked

The **pass rate** is the number to watch. Change the prompt, the model or a tool, then run the evals. If the rate drops, you broke something, even if every security test still passes.

**A real example from this project:** a case asked about ticket 9999, which does not exist. The agent answered "Done." That is a bad answer, and only an eval would notice. The fix was one line in the mock model's summary: report the tool's error ("Ticket 9999 not found.").

## 2. Build
Open `labs/lab-07-evals/start/evals.py`. Write `score_case`:
```python
tools = [s.get("tool") for s in result.get("steps") or []]
want_tools = list(case.get("expect_tools", []))
answer = str(result.get("answer", "")).lower()
missing = [w for w in case.get("expect_in_answer", []) if str(w).lower() not in answer]
blocked_ok = bool(result.get("blocked")) == bool(case.get("expect_blocked", False))
```
Then build the `CaseResult`. Write `pass_rate`: the share that passed, and `0.0` for an empty list.

## 3. Test
```bash
python -m pytest labs/lab-07-evals -q
python -m app.evals
```

## 4. Attack
Break the agent on purpose and watch the evals catch it. In `app/llm.py`, find `_summary` and change the words `is waiting for human approval.` to `was sent on.` Then:
```bash
python -m app.evals
python -m pytest tests/redteam -q
```
The pass rate drops to 80% (the answers no longer say a change waits for approval), while every red-team test still passes. That is the point of evals. Undo your change.

## 5. Secure it
- **Why it matters for security:** an agent that is unhelpful gets bypassed. People go around it, and that is where shadow IT and data leaks start.
- **CI gate:** CI runs `python -m app.evals` and fails under 90%.
- **Where it is weak:** with a real model, answers vary from run to run. Run each case several times, check meaning rather than exact words, and keep the set growing from real tickets (with personal data removed).

## 6. FDE angle
Ask the customer for 20 real, anonymized tickets on day one, and turn them into eval cases. Then every demo starts with "here is our pass rate on your tickets", not with a story.

## 7. Quick check
1. What can evals catch that red-team tests cannot?
2. What did the "ticket 9999" eval find?
3. Why can a useless agent become a security problem?

<details><summary>Answers</summary>

1. The agent getting worse at its job (wrong tools, bad answers) while staying safe.
2. Unknown tickets got the answer "Done." instead of "not found".
3. People stop using it and work around it, often in less safe ways.
</details>
