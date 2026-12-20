import json

from agent_guardrails import AuditLog


def test_audit_chain_and_tamper_detection(tmp_path):
    path = tmp_path / "a.jsonl"
    log = AuditLog(path, sink=None)
    for i in range(3):
        log.write("step", "alice", f"r{i}", n=i)
    assert log.verify() == (True, 3)

    # Reopening continues the same chain.
    AuditLog(path, sink=None).write("step", "bob", "r3")
    assert AuditLog(path, sink=None).verify() == (True, 4)

    lines = path.read_text().splitlines()
    e = json.loads(lines[1])
    e["actor"] = "mallory"
    lines[1] = json.dumps(e, sort_keys=True)
    path.write_text("\n".join(lines) + "\n")
    assert log.verify() == (False, 2)


def test_audit_detects_deleted_line(tmp_path):
    path = tmp_path / "a.jsonl"
    log = AuditLog(path, sink=None)
    for i in range(3):
        log.write("step", "alice", n=i)
    lines = path.read_text().splitlines()
    path.write_text("\n".join([lines[0], lines[2]]) + "\n")
    assert log.verify() == (False, 2)
