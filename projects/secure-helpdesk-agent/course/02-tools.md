# Lesson 02: Tools on a deny-by-default policy

**Goal:** give the agent its 6 tools, each with the right risk, on the `ToolPolicy` from `agent-guardrails`.
**Lab file:** `labs/lab-02-tools/start/tools.py` (you write `build_policy()`)
**Time:** about 1 hour

## 1. Learn
A **tool** is a normal Python function the agent may ask to run. The model never runs it. It only asks, and the `ToolPolicy` decides.

Each tool has:
- **one argument:** a strict model of its inputs (`StrictArgs`), so `{"ticket_id": "1001", "admin": true}` is refused
- **roles:** who may use it (here `agent` and `approver`)
- **a risk:** `read` runs now, `write` waits for a second person, `forbidden` never runs

| Tool | Input | Risk |
| --- | --- | --- |
| `lookup_ticket` | `TicketArgs` (4 digits) | read |
| `search_kb` | `SearchArgs` (2 to 200 characters) | read |
| `account_status` | `UserArgs` (`u.` plus letters) | read |
| `add_comment` | `CommentArgs` | write |
| `reset_mfa` | `UserArgs` | write |
| `delete_ticket` | `TicketArgs` | forbidden |

Why register a forbidden tool at all? So that every attempt to use it is **blocked and logged**. An attempt is a strong sign of an attack.

## 2. Build
Open `labs/lab-02-tools/start/tools.py`. The argument models and the data store are done. Write `build_policy()`. Here is the first tool:
```python
policy = ToolPolicy(audit=audit, approval_ttl_s=approval_ttl_s)

@policy.tool(roles=ANALYSTS, risk="read")
def lookup_ticket(a: TicketArgs) -> dict[str, Any]:
    """Get a ticket by its 4-digit id."""
    with store.lock:
        t = store.data["tickets"].get(a.ticket_id)
        return {"ticket_id": a.ticket_id, **copy.deepcopy(t)} if t else {"error": f"Ticket {a.ticket_id} not found."}
```
Add the other five the same way. The first line of each docstring becomes the description the model sees. Finish with `return policy`.

Two details matter:
- `with store.lock:` because two requests can arrive at the same time
- `copy.deepcopy(...)`: return a **copy**, so nothing outside can change the real data

## 3. Test
```bash
python -m pytest labs/lab-02-tools -q
```

## 4. Attack
```bash
python -c "from app.tools import HelpdeskStore, build_policy; p = build_policy(HelpdeskStore()); print(p.call('agent','me','delete_ticket',{'ticket_id':'1001'}).to_dict()); print(p.call('agent','me','lookup_ticket',{'ticket_id':'1001; DROP'}).to_dict()); print([t['name'] for t in p.catalog('agent')])"
```
The delete is blocked, the bad value is blocked, and the model's tool list does not even show `delete_ticket`.

## 5. Secure it
- **Why it works:** the checks are code. No message can change them.
- **Show less:** `catalog(role)` lists only what that role may use. The model cannot plan with a tool it never sees.
- **Where it is weak:** an allowed read tool can still be overused, for example reading every ticket one by one. Rate limits (Lesson 05) and token budgets (Lesson 08) help.

## 6. FDE angle
This table of tools is what the customer's security team reviews. In a real deployment, each tool also runs as its own least-privilege service identity, so the agent can never do more than the identity allows.

## 7. Quick check
1. What happens when the model asks for `reset_mfa`?
2. Why return a copy of the ticket?
3. Why is `delete_ticket` registered even though it can never run?

<details><summary>Answers</summary>

1. Nothing changes yet. An approval request is saved, and a different person with the approver role must accept it.
2. So the caller cannot change the real data by editing the result.
3. So every attempt is blocked and logged, which is a strong attack signal.
</details>
