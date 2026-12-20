"""Lab test helper.

By default each lab's tests load YOUR file from the lab's start/ folder.
Set LAB_SOLUTION=1 to test the finished answer in src/agent_guardrails instead:
    LAB_SOLUTION=1 pytest labs -q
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
    if os.environ.get("LAB_SOLUTION") == "1":
        return importlib.import_module(f"agent_guardrails.{name}")
    folder = Path(request.module.__file__).parent
    path = folder / "start" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"lab_{folder.name.replace('-', '_')}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module
