"""Lab 03: build the data cleaner (defense against indirect prompt injection).

Fill in every TODO. Run the tests with:
    pytest labs/lab-03-untrusted-data -q
"""

from __future__ import annotations

import html
import json
from typing import Any

# You built this in Lesson 02. Here we use the finished version from the package.
from agent_guardrails.input_guard import InputGuard, normalize

REMOVED = "[REMOVED: possible hidden instructions]"


def sanitize(obj: Any, guard: InputGuard | None = None) -> tuple[Any, bool]:
    """Step 1: walk through the data and replace any string that looks like a trick.

    Returns (clean_copy, was_flagged).

    TODO:
      - g = guard or InputGuard()
      - If obj is a str: return (REMOVED, True) if g.find_injection(obj) else (obj, False)
      - If obj is a dict: build a new dict, calling sanitize() on every value.
        flagged is True if ANY value was flagged.
      - If obj is a list or tuple: same idea, return a list.
      - Anything else (numbers, True/False, None): return (obj, False)
    Hint: this function calls itself for nested data. That is called recursion.
    """
    raise NotImplementedError("TODO: write sanitize()")


def wrap_untrusted(source: str, data: Any) -> str:
    """Step 2: wrap data so the model sees it as data, not orders.

    TODO:
      1. body = data if it is a str, else json.dumps(data, default=str)
      2. safe_source = html.escape(normalize(source), quote=True)
      3. Escape the body with html.escape(normalize(body), quote=False)
         so a fake "</untrusted>" or "<system>" tag inside the data becomes harmless text.
      4. Return f'<untrusted source="{safe_source}">{escaped_body}</untrusted>'
    """
    raise NotImplementedError("TODO: write wrap_untrusted()")
