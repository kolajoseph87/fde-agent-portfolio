"""Lab test helper.

By default each lab's tests load YOUR file from the lab's start/ folder.
Set LAB_SOLUTION=1 to test the finished answer in app/ instead:
    LAB_SOLUTION=1 python -m pytest labs -q
"""

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def lab(request):
    name = request.module.LAB_MODULE
    folder = Path(request.module.__file__).parent
    if os.environ.get("LAB_SOLUTION") == "1":
        return importlib.import_module(f"app.{name}")
    path = folder / "start" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"lab_{folder.name.replace('-', '_')}_{name}", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def lab_file(request):
    """For labs that are not Python (lab 09): the path of your start file, or the answer."""
    folder = Path(request.module.__file__).parent
    if os.environ.get("LAB_SOLUTION") == "1":
        return ROOT / request.module.SOLUTION_FILE
    return folder / "start" / Path(request.module.SOLUTION_FILE).name
