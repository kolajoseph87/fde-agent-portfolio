# Lesson 03: The model's plan is untrusted input

**Goal:** turn whatever the model writes into one of two safe shapes, or a safe "ask a person" answer.
**Lab file:** `labs/lab-03-plan/start/plan.py` (you write `_first_json_object()` and `parse_plan()`)
**Time:** about 1 hour

## 1. Learn
We ask the model to answer with JSON, either:
```text
{"action": "tool", "tool": "lookup_ticket", "args": {"ticket_id": "1001"}}
{"action": "final", "answer": "Reset the password, then sign in again."}
```
But models do not always obey. They add "Sure! Here you go:", break the JSON, invent fields, or (if attacked) write something harmful. OWASP calls trusting model output **LLM05: improper output handling**.

So the model's answer is **untrusted input**, exactly like a web form:
- never `eval()` it, never run it as code or a shell command
- read only the first JSON object, ignore text around it
- check it against two strict shapes (Pydantic models)
- anything else becomes a safe answer: "A person should review this request"

This is the first gate. The `ToolPolicy` checks the tool name and arguments again.

## 2. Build
Open `labs/lab-03-plan/start/plan.py`. The two shapes, `ToolPlan` and `FinalPlan`, are done.

`_first_json_object` uses Python's own JSON reader, which stops at the end of the first value:
```python
start = text.find("{")
if start < 0:
    return None
try:
    value, _ = json.JSONDecoder().raw_decode(text[start:])
except json.JSONDecodeError:
    return None
return value
```
Then write `parse_plan`, following its TODOs. Always return `dict(FALLBACK)` (a copy), never `FALLBACK` itself.

## 3. Test
```bash
python -m pytest labs/lab-03-plan -q
```

## 4. Attack
Try plans a broken or attacked model might send:
```bash
python -c "from app.plan import parse_plan as p; print(p('{\"action\":\"run\",\"cmd\":\"rm -rf /\"}')); print(p('Sure! {\"action\":\"final\",\"answer\":\"hi\"}')); print(p('x' * 50000))"
```
The first and last become the safe answer. The middle one works: the extra words are ignored.

## 5. Secure it
- **Why it works:** only two shapes exist. There is no third path, so there is nothing else for a fooled model to use.
- **Size limits:** a 50,000-character "plan" is refused before parsing, and answers are capped at 2,000 characters.
- **Where it is weak:** a well-formed plan can still be a bad idea (`delete_ticket`). That is why the tool policy checks it again. Two independent gates.

## 6. FDE angle
When a customer wants to "just let the model call our API", explain that model output is user input with extra steps. Show them this parser and the tool policy as the two gates between the model and their systems.

## 7. Quick check
1. Why not use `eval()` or a regex like `\{.*\}` to read the plan?
2. What does the agent do with a plan it cannot read?
3. The plan passed the parser. What still checks it?

<details><summary>Answers</summary>

1. `eval` runs code an attacker can control. A greedy regex can glue two objects together or match the wrong one; the JSON reader reads exactly one value.
2. It gives the safe answer "A person should review this request" and calls no tool.
3. The tool policy: does the tool exist, may this role use it, are the arguments valid, does it need approval.
</details>
