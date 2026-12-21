import json
import shutil

LAB_MODULE = "report"


def test_platform_scores_31_of_31(lab, examples):
    assert lab.score(lab.run_all(examples / "snapshot-platform")) == (31, 31)


def test_before_finds_two_problems(lab, examples):
    assert {f.key for f in lab.run_all(examples / "snapshot-before") if not f.ok} == {"helpdesk-agent:ROLE-4", "platform:LOG-2"}


def test_load(lab, tmp_path):
    (tmp_path / "empty.json").write_text("  ")
    (tmp_path / "bad.json").write_text("{nope")
    (tmp_path / "ok.json").write_text('{"a": 1}')
    assert lab.load(tmp_path, "missing.json") is None
    assert lab.load(tmp_path, "empty.json") is None
    assert lab.load(tmp_path, "bad.json") is None
    assert lab.load(tmp_path, "ok.json") == {"a": 1}


def test_missing_files_are_failures(lab, tmp_path, examples):
    snap = tmp_path / "s"
    shutil.copytree(examples / "snapshot-platform", snap)
    (snap / "roles" / "helpdesk-agent.json").unlink()
    (snap / "keyvault.json").unlink()
    assert {f.title for f in lab.run_all(snap) if not f.ok} == {"Snapshot has keyvault.json", "Snapshot has roles/helpdesk-agent.json"}
    assert not all(f.ok for f in lab.run_all(tmp_path / "nothing-here"))


def test_bad_app_name_is_not_a_path(lab, tmp_path, examples):
    snap = tmp_path / "s"
    shutil.copytree(examples / "snapshot-platform", snap)
    apps = json.loads((snap / "apps.json").read_text())
    apps[0]["name"] = "../../secret"
    (snap / "apps.json").write_text(json.dumps(apps))
    assert any(f.title == "Snapshot has roles/../../secret.json" for f in lab.run_all(snap))
