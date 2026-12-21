"""Lab test helper.

By default each lab's tests load YOUR file from the lab's start/ folder.
Set LAB_SOLUTION=1 to test the finished answer instead (src/agent_guardrails,
or the lab's own solution/ folder when it has one):
    LAB_SOLUTION=1 python -m pytest labs -q
"""

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import pytest


@pytest.fixture
def lab(request):
    name = request.module.LAB_MODULE
    folder = Path(request.module.__file__).parent
    solution = os.environ.get("LAB_SOLUTION") == "1"
    if solution and not (folder / "solution").exists():
        return importlib.import_module(f"agent_guardrails.{name}")
    path = folder / ("solution" if solution else "start") / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"lab_{folder.name.replace('-', '_')}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module
