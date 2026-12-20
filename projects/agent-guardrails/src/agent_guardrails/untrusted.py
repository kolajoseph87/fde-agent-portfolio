"""Handling data from tools, documents and web pages (indirect prompt injection).

Anything a tool returns may contain hidden instructions. Sanitize it field by
field, then wrap it so the model is told it is data, not orders.
"""

from __future__ import annotations

import html
import json
from typing import Any

from .input_guard import InputGuard, normalize

REMOVED = "[REMOVED: possible hidden instructions]"


def sanitize(obj: Any, guard: InputGuard | None = None) -> tuple[Any, bool]:
    """Replace any string that looks like an injection. Returns (clean_copy, was_flagged)."""
    g = guard or InputGuard()
    if isinstance(obj, str):
        return (REMOVED, True) if g.find_injection(obj) else (obj, False)
    if isinstance(obj, dict):
        out: dict[Any, Any] = {}
        flagged = False
        for k, v in obj.items():
            out[k], f = sanitize(v, g)
            flagged |= f
        return out, flagged
    if isinstance(obj, (list, tuple)):
        pairs = [sanitize(v, g) for v in obj]
        return [p[0] for p in pairs], any(p[1] for p in pairs)
    return obj, False


def wrap_untrusted(source: str, data: Any) -> str:
    """Return data as an escaped <untrusted> block for the model's context."""
    body = data if isinstance(data, str) else json.dumps(data, default=str)
    safe_source = html.escape(normalize(source), quote=True)
    return f'<untrusted source="{safe_source}">{html.escape(normalize(body), quote=False)}</untrusted>'
