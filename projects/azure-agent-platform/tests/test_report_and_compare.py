import json
import shutil

from agent_platform import __main__ as cli
from agent_platform.compare import compare
from agent_platform.findings import Finding
from agent_platform.ontestoff import on_test_off
from agent_platform.report import read_saved, run_all, save, score

# ---------- report ----------


def test_platform_example_all_ok(examples):
    findings = run_all(examples / "snapshot-platform")
    assert all(f.ok for f in findings)
    assert score(findings) == (31, 31)


def test_before_example_has_two_failures(examples):
    bad = {f.key for f in run_all(examples / "snapshot-before") if not f.ok}
    assert bad == {"helpdesk-agent:ROLE-4", "platform:LOG-2"}


def test_missing_and_broken_files_fail(tmp_path, examples):
    snap = tmp_path / "snap"
    shutil.copytree(examples / "snapshot-platform", snap)
    (snap / "keyvault.json").unlink()
    (snap / "registry.json").write_text("")
    (snap / "workspace.json").write_text("{not json")
    (snap / "roles" / "helpdesk-agent.json").unlink()
    bad = [f for f in run_all(snap) if not f.ok]
    assert {f.title for f in bad} == {
        "Snapshot has keyvault.json", "Snapshot has registry.json",
        "Snapshot has workspace.json", "Snapshot has roles/helpdesk-agent.json",
    }


def test_no_apps_file_fails(tmp_path):
    assert not all(f.ok for f in run_all(tmp_path))


def test_bad_app_name_in_snapshot_is_not_used_as_a_path(tmp_path, examples):
    snap = tmp_path / "snap"
    shutil.copytree(examples / "snapshot-platform", snap)
    apps = json.loads((snap / "apps.json").read_text())
    apps[0]["name"] = "../../etc/passwd"
    (snap / "apps.json").write_text(json.dumps(apps))
    assert any(f.title == "Snapshot has roles/../../etc/passwd.json" and not f.ok for f in run_all(snap))


def test_save_and_read_back(tmp_path, examples):
    findings = run_all(examples / "snapshot-platform")
    save(findings, tmp_path / "r.json")
    assert read_saved(tmp_path / "r.json") == findings


def test_unknown_status_reads_as_fail():
    assert Finding.from_dict({"rule": "X", "status": "maybe"}).status == "fail"


# ---------- compare ----------


def _f(rule, status, subject="platform"):
    return Finding("a", rule, rule, status, "", subject)


def test_compare_fixed_still_new():
    before = [_f("A", "fail"), _f("B", "fail"), _f("C", "pass")]
    after = [_f("A", "pass"), _f("B", "fail"), _f("C", "fail"), _f("D", "fail")]
    c = compare(before, after)
    assert c.fixed == ["platform:A"]
    assert c.still_failing == ["platform:B"]
    assert c.new_failures == ["platform:C", "platform:D"]
    assert c.regressed and c.before == (1, 3) and c.after == (1, 4)


def test_accepted_risk_is_not_a_failure():
    assert compare([_f("A", "accepted")], [_f("A", "accepted")]).new_failures == []


# ---------- command line ----------


def test_cli_check_and_compare(tmp_path, examples, capsys):
    before, after = tmp_path / "b.json", tmp_path / "a.json"
    assert cli.main(["check", str(examples / "snapshot-before"), "--save", str(before)]) == 1
    assert cli.main(["check", str(examples / "snapshot-platform"), "--save", str(after)]) == 0
    assert cli.main(["compare", str(before), str(after)]) == 0
    assert cli.main(["compare", str(after), str(before)]) == 1
    out = capsys.readouterr().out
    assert "Before: 29 of 31 OK" in out and "31 of 31 checks OK" in out


def test_cli_names(capsys):
    assert cli.main(["names", "00000000-0000-0000-0000-000000000000"]) == 0
    assert "kv-agentplat-" in capsys.readouterr().out


# ---------- on, test, off ----------


class FakeApp:
    def __init__(self, fail_scale_down=0, fail_scale_up=False):
        self.replicas, self.calls = 0, []
        self.fail_scale_down, self.fail_scale_up = fail_scale_down, fail_scale_up

    def scale(self, n):
        self.calls.append(n)
        if n == 1 and self.fail_scale_up:
            raise RuntimeError("azure error")
        if n == 0 and self.fail_scale_down > 0:
            self.fail_scale_down -= 1
            raise RuntimeError("busy")
        self.replicas = n


def test_pass_and_off():
    app = FakeApp()
    r = on_test_off(app.scale, lambda: True, lambda: 0)
    assert (r.status, r.exit_code, r.scaled_back, app.replicas) == ("passed", 0, True, 0)


def test_failed_test_still_off():
    app = FakeApp()
    r = on_test_off(app.scale, lambda: True, lambda: 3)
    assert (r.status, r.exit_code, app.replicas) == ("failed", 3, 0)


def test_crash_still_off():
    app = FakeApp()

    def boom():
        raise RuntimeError("test crashed")

    assert on_test_off(app.scale, lambda: True, boom).status == "error" and app.replicas == 0


def test_not_ready_skips_test():
    app, ran = FakeApp(), []
    r = on_test_off(app.scale, lambda: False, lambda: ran.append(1) or 0)
    assert r.status == "not-ready" and ran == [] and app.replicas == 0


def test_scale_up_error_still_tries_off():
    app = FakeApp(fail_scale_up=True)
    r = on_test_off(app.scale, lambda: True, lambda: 0)
    assert r.status == "error" and app.calls[-1] == 0 and r.scaled_back


def test_scale_down_retries_then_reports():
    assert on_test_off(FakeApp(fail_scale_down=2).scale, lambda: True, lambda: 0).scaled_back
    assert not on_test_off(FakeApp(fail_scale_down=9).scale, lambda: True, lambda: 0).scaled_back
