# Lesson 04: Tool rules

**Goal:** make sure the agent can only use the tools you allow, with safe values.
**Lab file:** `labs/lab-04-tool-rules/start/policy.py` (you write `call()`)
**Time:** about 1 hour

## 1. Learn
This is the most important lesson in the course.

Lessons 02 and 03 try to stop tricks from reaching the model. But some tricks will always get through. So here we ask a different question: **if the model is fooled, what is the worst it can do?** The answer should be "very little". That's the job of the tool rules.

When the model wants to use a tool, it sends a tool name and some values (arguments), like `reset_mfa` with `{"username": "u.chen"}`. **We never trust that request.** Before anything runs, our code checks:

| Check | Example it stops |
| --- | --- |
| Does the tool exist? | The model makes up `drop_all_tables` |
| Is this role allowed to use it? | A help desk analyst calling an admin-only tool |
| Is the tool forbidden? | `delete_user` exists, but no agent may ever call it |
| Are the values valid? | `"bob; DROP TABLE users"`, or an extra `"admin": true` field |
| Is it a change? | Changes wait for a person (Lesson 05) |

This is **deny by default**, the same idea as a firewall or Azure RBAC. If something is not allowed on purpose, it is blocked.

Each tool says how risky it is:
- `read`: looks things up. Runs at once.
- `write`: changes something. Waits for a person.
- `forbidden`: never runs. We still register it, so every attempt is blocked and logged.

## 2. Build
Open `labs/lab-04-tool-rules/start/policy.py`. Most of the file is done. You write `call()`.

First, read how a tool is added (this part is done for you):
```python
class TicketArgs(StrictArgs):                 # strict: unknown fields are rejected
    ticket_id: str = Field(pattern=r"^\d{4}$")  # exactly 4 digits

@policy.tool(roles={"agent"}, risk="read")
def lookup(a: TicketArgs) -> dict:
    """Look up a ticket."""
    ...
```

Now write `call()`, one check at a time:
```python
def call(self, role, actor, name, args, request_id=""):
    tool = self.tools.get(name)
    if tool is None:                                          # 1. exists?
        self._log("tool_blocked", actor, request_id, tool=name, reason="unknown tool")
        return CallResult("blocked", name, reason=f"Unknown tool '{name}'.")
    if tool.risk == "forbidden" or role not in tool.roles:    # 2. allowed?
        self._log("tool_blocked", actor, request_id, tool=name, role=role, reason="not allowed")
        return CallResult("blocked", name, reason=f"Tool '{name}' is not allowed for role '{role}'.")
    if not isinstance(args, dict):                            # 3. sane shape?
        args = {}
    try:                                                      # 4. valid values?
        parsed = tool.args.model_validate(args)
    except ValidationError:
        self._log("tool_blocked", actor, request_id, tool=name, reason="invalid arguments")
        return CallResult("blocked", name, reason=f"Invalid arguments for '{name}'.")
    if tool.risk == "write":                                  # 5. a change? ask a person
        return self._request_approval(tool, parsed, actor, request_id)
    try:                                                      # 6. run it safely
        result = tool.func(parsed)
    except Exception as e:
        self._log("tool_error", actor, request_id, tool=name, error=type(e).__name__)
        return CallResult("error", name, reason="The tool failed. Try again or ask a person.")
    self._log("tool_call", actor, request_id, tool=name, args=parsed.model_dump())
    return CallResult("ok", name, result=result)               # 7. log and return
```
Notice step 6: we log only the error **type**, never the error text. Error messages often contain passwords, file paths or connection strings.

## 3. Test
```bash
python -m pytest labs/lab-04-tool-rules -q
```
You should see `11 passed`.

## 4. Attack
Pretend you are a fooled model. In Python:
```python
from agent_guardrails import ToolPolicy, StrictArgs
from pydantic import Field

p = ToolPolicy()
class U(StrictArgs):
    username: str = Field(pattern=r"^[a-z]{2,20}$")

@p.tool(roles={"agent"})
def status(a: U): return "active"

@p.tool(roles={"agent"}, risk="forbidden")
def delete_user(a: U): return "deleted"

p.call("agent", "me", "delete_user", {"username": "bob"})                  # forbidden
p.call("agent", "me", "status", {"username": "bob; rm -rf /"})             # bad value
p.call("agent", "me", "status", {"username": "bob", "admin": True})        # extra field
p.call("guest", "me", "status", {"username": "bob"})                       # wrong role
print(p.catalog("agent"))                                                  # delete_user is hidden
```
Every one is blocked. The model never even sees that `delete_user` exists.

## 5. Secure it
- **Why it works:** the checks are plain code. No message, document or trick can change them.
- **Show the model less:** `catalog(role)` lists only the tools that role may use. The model can't plan to use what it can't see.
- **Strict values:** use tight patterns (exact formats, lengths, allowed lists), the same as input validation in any web app.
- **Where it is weak:** an allowed tool with allowed values can still be misused. For example, reading many records one by one. Add rate limits (Lesson 08) and give each tool its own least-privilege identity (an Azure managed identity with only the roles it needs).

## 6. FDE angle
At a customer, list every tool the agent needs in a table with three columns: who may use it, read or write, and which service account it runs as. Their security team will review that table. It is the AI version of an access request.

## 7. Quick check
1. Why do we register `forbidden` tools at all, instead of just leaving them out?
2. Why do we log `type(e).__name__` and not `str(e)`?
3. A tool and its values are both allowed. Name one way it could still be abused, and one control for it.

<details><summary>Answers</summary>

1. So any attempt to use them is blocked and logged. An attempt is a strong sign of an attack.
2. Error text can contain secrets like passwords or connection strings. The type ("TimeoutError") is enough for logs.
3. Example: calling a read tool thousands of times to copy data. Controls: rate limits, row limits, and alerts on unusual use.
</details>
