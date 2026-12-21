# Lesson 05: Human approval

**Goal:** the agent can suggest changes, but a person must approve them.
**Lab file:** `labs/lab-05-human-approval/start/policy.py` (you write `pending()` and `decide()`)
**Time:** about 1 hour

## 1. Learn
Some actions are too risky for an AI to do alone: resetting MFA, changing access, paying an invoice, deleting data. For these, the agent creates a **request**, and a person decides.

This is called **human in the loop**. To work, it needs four rules:

| Rule | Why |
| --- | --- |
| Only approver roles can decide | An analyst can't approve their own work |
| Never your own request | **Separation of duties.** If an attacker fools the agent while using your account, they still can't approve the change |
| Each request is used once | Stops "replay": approving once and running the action again and again |
| Requests expire (1 hour by default) | An old request may no longer be right or safe |

A real attack this stops: **help desk social engineering.** Attackers call a help desk, pretend to be an employee, and ask for an MFA reset. With this design, the agent can prepare the reset, but a second person must check and approve it.

## 2. Build
Open `labs/lab-05-human-approval/start/policy.py`. `call()` is finished (it is your Lab 04 answer). When a `write` tool is called, `_request_approval()` saves an `Approval` with status `pending`.

**Step 1: `pending()`.** Return the waiting requests, and expire the old ones.
```python
def pending(self):
    now = time.time()
    with self._lock:
        out = []
        for a in self.store.pending():
            if now - a.created > self.ttl:
                a.status = "expired"
                self.store.put(a)
            else:
                out.append(a)
        return out
```

**Step 2: `decide()`.** Check every rule **before** anything runs.
```python
def decide(self, approval_id, approver, approver_role, approve, request_id=""):
    with self._lock:
        a = self.store.get(approval_id)
        if approver_role not in self.approver_roles:
            raise PolicyError("Your role cannot approve requests.")
        if a is None or a.status != "pending":
            raise PolicyError("Approval request not found or already decided.")
        if time.time() - a.created > self.ttl:
            a.status = "expired"
            self.store.put(a)
            raise PolicyError("Approval request has expired.")
        if a.requested_by == approver:
            raise PolicyError("You cannot approve your own request (separation of duties).")
        a.status, a.decided_by = ("approved" if approve else "rejected"), approver
        self.store.put(a)
    self._log("approval_decided", approver, request_id, approval_id=a.id, tool=a.tool, status=a.status)
    if not approve:
        return CallResult("blocked", a.tool, reason="Rejected by approver.")
    tool = self.tools[a.tool]
    try:
        result = tool.func(tool.args.model_validate(a.args))
    except Exception as e:
        self._log("tool_error", approver, request_id, tool=a.tool, error=type(e).__name__)
        return CallResult("error", a.tool, reason="The tool failed after approval.")
    self._log("tool_call", approver, request_id, tool=a.tool, args=a.args, approval_id=a.id)
    return CallResult("ok", a.tool, result=result)
```
Why `with self._lock`? If two approvers click "approve" at the same moment, the lock makes sure only one wins. Without it, the action could run twice.

## 3. Test
```bash
python -m pytest labs/lab-05-human-approval -q
```
You should see `2 passed`. Each test checks many rules at once.

## 4. Attack
Try to break the rules:
```python
r = policy.call("approver", "bob", "close", {"ticket_id": "1003"})
policy.decide(r.approval_id, "bob", "approver", True)     # approve your own -> PolicyError
policy.decide(r.approval_id, "alice", "agent", True)      # wrong role -> PolicyError
policy.decide(r.approval_id, "carol", "approver", True)   # works
policy.decide(r.approval_id, "dave", "approver", True)    # replay -> PolicyError
```

## 5. Secure it
- **Why it works:** the agent can only ask. Real changes need a second, real person.
- **Show the approver the facts:** the request holds the exact tool and values, already checked. The approver sees exactly what will happen.
- **Where it is weak:**
  - "Approval fatigue": people click approve without reading. Keep requests rare and clear, and only for real risk.
  - Who the approver is depends on your login system. Use strong sign-in (Entra ID with MFA) for approvers.
  - The memory store only works for one app instance. For production, save approvals in a database (`ApprovalStore` lets you swap it).

## 6. FDE angle
Ask the customer: "Which actions must never happen without a person?" Write the answers down as `write` tools. Then ask: "Who approves each one, and how fast?" A request that waits 3 days kills adoption, so set a clear approval time with the business.

## 7. Quick check
1. What is separation of duties, and what attack does it stop here?
2. What is a replay, and which check stops it?
3. Why does the lock matter?

<details><summary>Answers</summary>

1. The person who asks can't approve. It stops an attacker (or a fooled agent) using one account to request and approve a change.
2. Using one approval many times. The `status != "pending"` check: once decided, it can't be used again.
3. Two approvals at the same moment could both pass the checks and run the action twice. The lock lets only one through.
</details>
