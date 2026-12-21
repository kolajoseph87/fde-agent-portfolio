"""LAB START FILE (lab 03), finished.
The answer to compare with is in app/plan.py.

The model's plan is untrusted input (OWASP LLM05: improper output handling).

A model answers with text. We never run that text, never eval it, and never trust its
shape. parse_plan() turns it into one of two safe, checked shapes, or into a safe
"final" answer that asks a person to look:

    {"action": "tool", "tool": "<name>", "args": {...}}
    {"action": "final", "answer": "<text>"}

The tool name and args are checked again by the ToolPolicy. This is only the first gate.
"""

from __future__ import annotations

import json
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

MAX_PLAN_CHARS = 20_000
MAX_ANSWER_CHARS = 2_000
FALLBACK: dict[str, Any] = {"action": "final", "answer": "I could not produce a valid plan. A person should review this request."}


class ToolPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: Literal["tool"]
    tool: str = Field(pattern=r"^[a-z][a-z_]{1,39}$")
    args: dict[str, Any] = Field(default_factory=dict)


class FinalPlan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    action: Literal["final"]
    answer: str = Field(max_length=MAX_ANSWER_CHARS)


def _first_json_object(text: str) -> Any:
    """Read the first JSON value that starts at a '{'. Text before it (like 'Sure!') is ignored."""
    start = text.find("{")
    if start < 0:
        return None
    try:
        value, _ = json.JSONDecoder().raw_decode(text[start:])
    except json.JSONDecodeError:
        return None
    return value


def parse_plan(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        candidate: Any = raw
    elif isinstance(raw, str):
        if len(raw) > MAX_PLAN_CHARS:
            return dict(FALLBACK)
        candidate = _first_json_object(raw)
    else:
        return dict(FALLBACK)
    if not isinstance(candidate, dict):
        return dict(FALLBACK)
    try:
        if candidate.get("action") == "tool":
            return ToolPlan.model_validate(candidate).model_dump()
        if candidate.get("action") == "final":
            return FinalPlan.model_validate(candidate).model_dump()
    except ValidationError:
        pass
    return dict(FALLBACK)
