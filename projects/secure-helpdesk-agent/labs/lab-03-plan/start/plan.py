"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/plan.py.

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
    # TODO: find the first '{' in text; if none, return None
    # TODO: use json.JSONDecoder().raw_decode(text[start:]) and return the value
    # TODO: if it raises json.JSONDecodeError, return None
    raise NotImplementedError("TODO: write _first_json_object()")


def parse_plan(raw: Any) -> dict[str, Any]:
    # TODO: a dict is the candidate; a str longer than MAX_PLAN_CHARS returns dict(FALLBACK)
    # TODO: a str becomes a candidate with _first_json_object; anything else returns dict(FALLBACK)
    # TODO: if the candidate is not a dict, return dict(FALLBACK)
    # TODO: action 'tool' -> ToolPlan.model_validate(...).model_dump(); 'final' -> FinalPlan...
    # TODO: on ValidationError or any other action, return dict(FALLBACK)
    raise NotImplementedError("TODO: write parse_plan()")
