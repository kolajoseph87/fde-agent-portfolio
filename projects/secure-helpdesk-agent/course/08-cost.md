# Lesson 08: Cost and token budgets

**Goal:** count the tokens each request uses, put a price on them, and stop at a daily budget per key.
**Lab file:** `labs/lab-08-cost/start/cost.py` (you write `cost_usd()`, `remaining()` and `charge()`)
**Time:** about 45 minutes

## 1. Learn
Models charge by the **token** (roughly 4 characters of English). One agent request calls the model several times, and each call sends the whole conversation so far. A loop, a very long message or an attacker can run up a large bill. OWASP calls this **LLM10: unbounded consumption**, and attackers call it "denial of wallet".

This project has three limits:
| Limit | Where | Stops |
| --- | --- | --- |
| Step budget | `StepBudget` (5 steps, 60 seconds) | one runaway request |
| Rate limit | per key and per IP, per minute | floods |
| **Token budget** | `TokenBudget`: 200,000 tokens per key per day | slow, steady overuse |

Every reply now includes its usage, for example `"usage": {"input_tokens": 802, "output_tokens": 99, "cost_usd": 0.0}`. The cost uses prices you set (`LLM_PRICE_IN_PER_MTOK`, `LLM_PRICE_OUT_PER_MTOK`), because prices change. Never hard-code them.

## 2. Build
Open `labs/lab-08-cost/start/cost.py`.

`cost_usd`: prices are per **million** tokens:
```python
return round(usage.input_tokens / 1e6 * price_in_per_mtok + usage.output_tokens / 1e6 * price_out_per_mtok, 6)
```
`remaining` and `charge`: use `with self._lock:` and call `self._roll()` first, which starts a new day when the date changes. Refuse negative tokens.

## 3. Test
```bash
python -m pytest labs/lab-08-cost -q
python -m pytest tests/test_api.py -q
```

## 4. Attack
Set a tiny budget and run out of it:
```bash
python -c "from app.agent import build_agent; from app.config import Settings; a = build_agent(Settings(env='test', audit_path='var/l08.jsonl', daily_token_budget=2000)); [print(a.run('Help with ticket 1003', 'agent', 'me', 'r').get('answer')[:60]) for _ in range(3)]"
```
The first request works. The second runs out of budget part way and stops. The third is refused before the model is even called. Over the API, that is HTTP 429.

## 5. Secure it
- **Why it works:** the budget is checked before the model is called, and charged after every call.
- **Audit:** every answer's audit entry has the tokens and cost, so you can see who used what.
- **Where it is weak:** the budget is in memory (one replica, reset on restart). For production, keep it in a shared store and add a budget alert in Azure, like the 25 USD alert on your subscription.

## 6. FDE angle
The first question from a customer's finance team is "what will this cost?". Show the usage in every reply, a cost per ticket from the evals run, and the hard daily limit. Predictable cost gets projects approved.

## 7. Quick check
1. Why does one request use more tokens than its message?
2. Why are prices settings and not code?
3. What happens when a key's budget is used up?

<details><summary>Answers</summary>

1. The agent calls the model several times, and each call sends the system prompt, the message and all tool results so far.
2. Prices change and differ by model. Code would quietly go out of date.
3. The agent refuses before calling the model, writes `token_budget_exceeded` to the audit log, and the API returns 429.
</details>
