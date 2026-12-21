# Lesson 07: The audit log

**Goal:** keep a record of everything the agent did, and know if anyone changed it.
**Lab file:** `labs/lab-07-audit-log/start/audit.py`
**Time:** about 1 hour

## 1. Learn
When something goes wrong, the first questions are: who asked, what did the agent do, and who approved it? You answer them from the audit log. Auditors (SOC 2, HIPAA, SOX) also ask for it.

A plain log file has a problem: an attacker, or an insider, can edit or delete lines to hide what happened. We make tampering **visible** with a **hash chain**:

- Each entry stores the hash (a SHA-256 fingerprint) of the entry before it.
- Change one letter in an old entry, and its fingerprint changes. Then the next entry's "previous hash" no longer matches.
- `verify()` walks the chain and reports the first broken line.

This is the same idea that blockchains and git use.

```text
entry 1: {..., prev: 000…0, hash: A}
entry 2: {..., prev: A,     hash: B}
entry 3: {..., prev: B,     hash: C}   <- change entry 2, and B no longer matches
```

## 2. Build
Open `labs/lab-07-audit-log/start/audit.py`. `_digest()` and `_read_last_hash()` are done for you.

**Step 1. `write()`.**
```python
def write(self, event, actor, request_id="", **data):
    with self._lock:
        body = {"time": datetime.now(UTC).isoformat(), "event": event, "actor": actor,
                "request_id": request_id, "data": data, "prev": self._last}
        entry = {**body, "hash": _digest(body)}
        with self.path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True, default=str) + "\n")
        self._last = entry["hash"]
    if self.sink:
        self.sink(entry)
    return entry
```
- `"a"` opens the file in append mode: we only ever add lines.
- The lock keeps two requests from writing at once and breaking the chain.
- The sink sends a copy somewhere else (stdout, which Azure Log Analytics collects).

**Step 2. `verify()`.**
```python
def verify(self):
    prev, n = GENESIS, 0
    for n, entry in enumerate(self.events(), start=1):
        stored = entry.pop("hash", None)
        if entry.get("prev") != prev or _digest(entry) != stored:
            return False, n
        prev = stored
    return True, n
```

## 3. Test
```bash
python -m pytest labs/lab-07-audit-log -q
```
You should see `2 passed`. The tests edit a line and delete a line, then check that `verify()` catches both.

## 4. Attack
Be the insider:
```bash
python3 -c "
from agent_guardrails import AuditLog
log = AuditLog('var/demo.jsonl', sink=None)
log.write('approval_decided', 'carol', approval_id='x1', status='approved')
log.write('tool_call', 'carol', tool='reset_mfa')
print(log.verify())"
```
Now open `var/demo.jsonl` in your editor, change `carol` to `dave` in the first line, save, and run `verify()` again. It returns `(False, 1)`.

Now try a smarter attack: also recompute every hash after your edit. It works, and the chain looks fine again. **This is why the sink matters.** The copy in Log Analytics still says `carol`, and the attacker can't edit that one.

## 5. Secure it
- **What the chain proves:** nobody changed or removed lines in the middle without it showing.
- **What it does not stop:** deleting the whole file, or rebuilding the whole chain. Defense: send every entry to a separate, append-only store the app can't change (Log Analytics, or immutable blob storage with a retention lock).
- **What to log:** who, what, when, which request, and the result. **What not to log:** passwords, tokens and full personal records. Log IDs, not data.
- **Keep it:** set a retention period (the book suggests 90 to 180 days for agent logs, often longer for compliance).

## 6. FDE angle
Show the customer's auditor one full story from the log: the request, the tool calls, the approval and who approved it, all linked by `request_id`. Then show `verify()` catching an edited line. That 2-minute demo answers many audit questions at once.

## 7. Quick check
1. Why does changing one old entry break the chain?
2. What can an attacker still do, and what stops it?
3. Why does the log use a lock?

<details><summary>Answers</summary>

1. Its hash changes, so the next entry's `prev` no longer matches.
2. Delete the whole file or rebuild the whole chain. A second copy in a separate, append-only store stops it.
3. Two writes at the same time could both use the same "previous hash", which breaks the chain.
</details>
