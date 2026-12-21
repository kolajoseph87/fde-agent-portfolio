"""Lab test helper.

By default each lab's tests load YOUR file from the lab's start/ folder.
Set LAB_SOLUTION=1 to test the finished answer instead (src/agent_platform):
    LAB_SOLUTION=1 python -m pytest labs -q
"""

import copy
import importlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


@pytest.fixture
def lab(request):
    name = request.module.LAB_MODULE
    folder = Path(request.module.__file__).parent
    if os.environ.get("LAB_SOLUTION") == "1":
        return importlib.import_module(f"agent_platform.{name}")
    path = folder / "start" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"lab_{folder.name.replace('-', '_')}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _read(name):
    return json.loads((EXAMPLES / "snapshot-platform" / name).read_text())


@pytest.fixture
def good():
    """Fresh copies of the good example snapshot (made-up data)."""
    return copy.deepcopy({
        "vnet": _read("vnet.json"), "env": _read("environment.json"), "registry": _read("registry.json"),
        "keyvault": _read("keyvault.json"), "app": _read("apps.json")[0], "roles": _read("roles/helpdesk-agent.json"),
        "meta": _read("meta.json"),
    })


@pytest.fixture
def examples():
    return EXAMPLES


@pytest.fixture
def fails():
    return lambda findings: {f.rule for f in findings if f.status == "fail"}
