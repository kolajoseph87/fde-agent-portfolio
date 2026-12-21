from pathlib import Path

LAB_MODULE = "shipcheck"
ROOT = Path(__file__).resolve().parents[2]


def test_allow_list_passes(lab):
    assert lab.check_dockerignore("# comment\n\n*\n!app/\n")[0].ok


def test_block_list_fails(lab):
    assert not lab.check_dockerignore(".git\n.venv\n")[0].ok
    assert not lab.check_dockerignore("")[0].ok


def test_real_files_pass(lab):
    checks = lab.check_dockerfile((ROOT / "Dockerfile").read_text()) + lab.check_dockerignore((ROOT.parent / ".dockerignore").read_text())
    assert all(c.ok for c in checks), [c.rule for c in checks if not c.ok]


def test_bad_dockerfile(lab):
    bad = "FROM python:latest\nENV API_KEY=abc\nADD https://example.com/x.sh /x.sh\nUSER root\n"
    assert {c.rule for c in lab.check_dockerfile(bad) if not c.ok} == {"SHIP-1", "SHIP-2", "SHIP-3", "SHIP-4", "SHIP-5"}
