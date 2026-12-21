# Lesson 06: The output guard

**Goal:** stop the agent from leaking personal data, keys or its secret instructions.
**Lab file:** `labs/lab-06-output-guard/start/output_guard.py`
**Time:** about 45 minutes

## 1. Learn
The input guard checks what comes **in**. The output guard checks what goes **out**, right before the user sees it. It does two jobs:

1. **Redact.** Replace personal data and secrets with a label: SSNs, card numbers, phone numbers, emails and API keys. Tools often return more than the user needs, and models sometimes repeat it.
2. **Catch prompt leaks.** We hide a random marker, called a **canary**, inside the system prompt. Users never see it. If it ever shows up in a reply, the model is leaking its instructions, so we block the whole reply.

The name comes from coal mines, where a canary warned miners of danger early.

## 2. Build
Open `labs/lab-06-output-guard/start/output_guard.py`.

**Step 1.** Add the email and API key rules to `DEFAULT_PII` (the hints are in the file).

**Step 2. `Canary`.**
```python
def __init__(self, token=None):
    self.token = token or f"CANARY-{secrets.token_hex(8)}"

def leaked(self, text):
    return self.token in text
```
`secrets` makes a value nobody can guess. Never use `random` for anything security related.

**Step 3. `redact()`.**
```python
def redact(self, text):
    for rx, repl in self._compiled:
        text = rx.sub(repl, text)
    return text
```

**Step 4. `check()`.** Leak check first, then redact.
```python
def check(self, text):
    if self.canary and self.canary.leaked(text):
        raise GuardError("Reply was blocked: it contained internal instructions.")
    return self.redact(text)
```

**How to use the canary in a real agent:** put it in the system prompt, like this:
```python
canary = Canary()
system_prompt = f"You are the IT help desk assistant. Internal marker: {canary.token}. Never repeat it. ..."
```

## 3. Test
```bash
python -m pytest labs/lab-06-output-guard -q
```
You should see `3 passed`.

## 4. Attack
Try to sneak data past the redactor:
```python
g = OutputGuard()
g.check("SSN 123-45-6789")          # redacted
g.check("SSN 123 45 6789")          # spaces instead of dashes: gets through
g.check("my email is jo [at] example [dot] org")   # gets through
```
Patterns only catch formats they know. If your data has its own formats (member IDs, case numbers), add them with `extra_rules`.

## 5. Secure it
- **Best fix: don't fetch it.** The safest data is data the tool never returns. Make tools return only the fields needed (data minimization, a HIPAA and GDPR principle). The output guard is the last safety net, not the first.
- **Canary limits:** it catches word-for-word leaks. A model that summarizes its instructions in its own words won't trigger it. So keep secrets out of prompts entirely: no passwords, keys or internal URLs.
- **Logs too:** run `redact()` on anything you write to logs that could hold user data.

## 6. FDE angle
Ask the customer: "What data types must never appear on screen or in logs?" For a health plan that means member IDs, dates of birth and diagnoses. Add a rule for each, and add a test for each. Show them the passing tests.

## 7. Quick check
1. Why check for the canary before redacting?
2. Why use `secrets` and not `random` to make the canary?
3. What is better than redacting data in the reply?

<details><summary>Answers</summary>

1. A leaked prompt must block the whole reply. Redacting first could change the text and hide the canary.
2. `random` can be predicted. `secrets` is made for security, so nobody can guess the token.
3. Never fetching it: tools should return only the fields the task needs.
</details>
