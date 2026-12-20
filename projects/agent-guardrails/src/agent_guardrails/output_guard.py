"""Checks on text going out to users: PII redaction and prompt-leak detection."""

from __future__ import annotations

import re
import secrets
from collections.abc import Iterable
from dataclasses import dataclass, field

from .input_guard import GuardError

DEFAULT_PII: tuple[tuple[str, str], ...] = (
    (r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED-SSN]"),
    (r"\b(?:\d[ -]?){13,16}\b", "[REDACTED-CARD]"),
    (r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", "[REDACTED-EMAIL]"),
    (r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b", "[REDACTED-PHONE]"),
    (r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}\b", "[REDACTED-KEY]"),
    (r"\bAKIA[0-9A-Z]{16}\b", "[REDACTED-KEY]"),
)


class Canary:
    """A random marker you put in the system prompt.

    If it ever appears in model output, the model is leaking its instructions.
    """

    def __init__(self, token: str | None = None) -> None:
        self.token = token or f"CANARY-{secrets.token_hex(8)}"

    def leaked(self, text: str) -> bool:
        return self.token in text


@dataclass
class OutputGuard:
    canary: Canary | None = None
    pii_rules: Iterable[tuple[str, str]] = DEFAULT_PII
    extra_rules: Iterable[tuple[str, str]] = ()
    _compiled: list[tuple[re.Pattern[str], str]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._compiled = [(re.compile(p), r) for p, r in (*self.pii_rules, *self.extra_rules)]

    def redact(self, text: str) -> str:
        for rx, repl in self._compiled:
            text = rx.sub(repl, text)
        return text

    def check(self, text: str) -> str:
        """Block prompt leaks, then redact PII. Returns safe text or raises GuardError."""
        if self.canary and self.canary.leaked(text):
            raise GuardError("Reply was blocked: it contained internal instructions.")
        return self.redact(text)
