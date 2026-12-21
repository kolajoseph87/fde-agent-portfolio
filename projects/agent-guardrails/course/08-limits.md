# Lesson 08: Limits

**Goal:** stop endless agent loops and floods of requests.
**Lab file:** `labs/lab-08-limits/start/limits.py`
**Time:** about 30 minutes

## 1. Learn
An agent decides its own next step. A confused or attacked model can loop forever: call a tool, read the result, call it again, and so on. Every loop costs money and time. Attackers can also send thousands of requests to run up your bill or knock the service over. OWASP calls this **unbounded consumption** (LLM10).

We add two limits:
1. **`StepBudget`**: per request, at most N steps and T seconds. When it runs out, stop and hand the task to a person.
2. **`RateLimiter`**: per user (or API key, or IP address), at most N requests per minute.

## 2. Build
Open `labs/lab-08-limits/start/limits.py`.

**Step 1. `StepBudget.tick()`.**
```python
def tick(self):
    self.steps += 1
    if self.steps > self.max_steps:
        raise BudgetExceeded(f"Step limit reached ({self.max_steps}).")
    if time.monotonic() - self.start > self.max_seconds:
        raise BudgetExceeded(f"Time limit reached ({self.max_seconds:.0f}s).")
```
`time.monotonic()` is a clock that never jumps back, even if someone changes the system time.

**Step 2. `RateLimiter.allow()`.** A "sliding window": remember the time of each recent call, and forget calls older than the window.
```python
def allow(self, key):
    now = time.monotonic()
    with self._lock:
        q = self._hits[key]
        while q and now - q[0] >= self.window:
            q.popleft()
        if len(q) >= self.limit:
            return False
        q.append(now)
        return True
```

## 3. Test
```bash
python -m pytest labs/lab-08-limits -q
```
You should see `2 passed`.

## 4. Attack
```python
from agent_guardrails import RateLimiter
r = RateLimiter(limit=5, window_s=60)
print([r.allow("attacker") for _ in range(8)])   # five True, then False
print(r.allow("someone-else"))                    # True: limits are per key
```
Now think like an attacker: if the limit is per API key, what if you make many keys? That's why you also limit per IP address, and why making new keys must itself be controlled.

## 5. Secure it
- **Pick limits from real use:** look at normal traffic, then set limits a bit above it. Too tight and real users get blocked.
- **Fail safe:** when a budget runs out, stop and say "a person will review this". Never just keep going.
- **Where it is weak:** this limiter lives in one app's memory. With two or more copies of the app, each copy counts on its own. For production, rate-limit at the gateway (Azure API Management or Front Door) or in Redis.
- **Also limit money:** set a token or cost budget per user per day. The `llm-gateway` project (F2) adds this.

## 6. FDE angle
Ask the customer for their expected users and requests per day, and their monthly AI budget. Turn those into limits, and show them a cost-per-request number. Buyers worry about surprise AI bills more than almost anything else.

## 7. Quick check
1. What does `StepBudget` protect against?
2. Why `time.monotonic()` and not `time.time()`?
3. Why doesn't an in-memory rate limiter work with three copies of the app?

<details><summary>Answers</summary>

1. A confused or attacked agent looping forever and running up cost.
2. `time.time()` can jump if the system clock changes. `monotonic()` only moves forward.
3. Each copy counts on its own, so a user gets three times the limit. Use a shared limiter (gateway or Redis).
</details>
