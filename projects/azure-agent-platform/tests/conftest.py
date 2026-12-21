import copy
import json
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _read(folder: str, name: str):
    return json.loads((EXAMPLES / folder / name).read_text())


@pytest.fixture
def good():
    """Fresh copies of the good platform snapshot, so a test can break one thing."""
    f = "snapshot-platform"
    return {
        "vnet": _read(f, "vnet.json"),
        "env": _read(f, "environment.json"),
        "registry": _read(f, "registry.json"),
        "keyvault": _read(f, "keyvault.json"),
        "workspace": _read(f, "workspace.json"),
        "diagnostics": _read(f, "keyvault-diagnostics.json"),
        "app": _read(f, "apps.json")[0],
        "roles": _read(f, "roles/helpdesk-agent.json"),
        "meta": _read(f, "meta.json"),
    }


@pytest.fixture
def examples() -> Path:
    return EXAMPLES


def failed(findings) -> set[str]:
    return {f.rule for f in findings if f.status == "fail"}


@pytest.fixture
def fails():
    return failed


@pytest.fixture
def clone():
    return copy.deepcopy
