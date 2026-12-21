# Lesson 04: The agent loop, with every guard in order

**Goal:** write `Agent.run()`, the loop that joins the model, the tools and every guard.
**Lab file:** `labs/lab-04-agent/start/agent.py` (you write `run()`)
**Time:** about 1.5 hours

## 1. Learn
The loop is: perceive, plan, act, repeat, answer. The security is in **the order** of the checks:

| # | Check | Stops |
| --- | --- | --- |
| 1 | `TokenBudget.allow` | a caller who used up today's budget |
| 2 | `InputGuard.check` | empty, too long, or known injection |
| 3 | `StepBudget.tick` (every round) | endless loops: max 5 steps, max 60 seconds |
| 4 | `parse_plan` | a broken or harmful plan |
| 5 | `ToolPolicy.call` | wrong tool, wrong role, bad values; changes wait |
| 6 | `sanitize` | hidden orders inside tool data |
| 7 | `wrap_untrusted` | the model mistaking data for orders |
| 8 | `OutputGuard.check` | prompt leaks and personal data in the answer |

And `AuditLog.write` records each step. Note what is **not** logged: the full message (only the first 300 characters) and never an API key.

## 2. Build
Open `labs/lab-04-agent/start/agent.py`. Everything is imported. Follow the 9 TODOs in `run()`. The heart of the loop:
```python
plan = parse_plan(raw)
if plan["action"] != "tool":
    answer = str(plan["answer"])
    break

name, args = plan["tool"], plan["args"]
outcome = self.policy.call(role, actor, name, args, request_id).to_dict()
outcome, flagged = sanitize(outcome, self.input_guard)
if flagged:
    self.audit.write("indirect_injection_removed", actor, request_id, tool=name)
ctx.steps.append(Step(tool=name, args=args, result=wrap_untrusted(name, outcome)))
trace.append(outcome)
```

## 3. Test
```bash
python -m pytest labs/lab-04-agent -q
```
The tests use a fake model that loops forever, and one that leaks the canary. Both must be stopped.

## 4. Attack
Move one check and watch a test fail. For example, run the input guard **after** writing the `request` audit entry. `test_input_guard_runs_first` fails: the attack text would now sit in your log. Put it back.

Then run the full red-team suite against your loop's answer:
```bash
python -m pytest tests/redteam -q
```

## 5. Secure it
- **Why it works:** every path out of the loop (final answer, step limit, budget) still goes through the output guard. There is no way around it.
- **Fail safe:** when anything is wrong, the agent stops and asks for a person. It never guesses.
- **Where it is weak:** the input guard is a pattern list; reworded attacks pass it. That is fine, because checks 4 to 8 do not depend on it. Defense in depth.

## 6. FDE angle
Draw this table on the whiteboard in the customer's architecture review. It answers "what if the model is tricked?" in one picture: it can only choose from allowed tools, with valid values, while a person approves changes and a log records everything.

## 7. Quick check
1. Why does the step budget tick at the start of every round, not once?
2. Why is tool output sanitized before the model sees it?
3. Which check runs on every way out of the loop?

<details><summary>Answers</summary>

1. A fooled model can keep asking for tools forever. Each round costs time and money, so each round is counted.
2. Tool data (like a ticket body) can hide orders. Removed text cannot fool the model.
3. The output guard, which blocks prompt leaks and redacts personal data.
</details>
