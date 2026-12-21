"""Lab 06: build the output guard. Run: python -m pytest labs/lab-06-output-guard -q"""

from __future__ import annotations

import re
import secrets
from collections.abc import Iterable
from dataclasses import dataclass, field

# Step 1: patterns for data that must never reach a user. Three are done for you.
# TODO: add two more rules (pattern, replacement):
#   - email addresses -> "[REDACTED-EMAIL]"   hint: r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
#   - API keys that start with sk-, pk- or rk- -> "[REDACTED-KEY]"   hint: r"\b(?:sk|pk|rk)-[A-Za-z0-9_-]{16,}\b"
DEFAULT_PII: tuple[tuple[str, str], ...] = (
    (r"\b\d{3}-\d{2}-\d{4}\b", "[REDACTED-SSN]"),
    (r"\b(?:\d[ -]?){13,16}\b", "[REDACTED-CARD]"),
    (r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b", "[REDACTED-PHONE]"),
)


class Canary:
    """Step 2: a random marker you hide in the system prompt."""

    def __init__(self, token: str | None = None) -> None:
        # TODO: self.token = token, or a new random one: f"CANARY-{secrets.token_hex(8)}"
        raise NotImplementedError("TODO: write Canary.__init__()")

    def leaked(self, text: str) -> bool:
        # TODO: return True if self.token appears in text
        raise NotImplementedError("TODO: write Canary.leaked()")


@dataclass
class OutputGuard:
    canary: Canary | None = None
    pii_rules: Iterable[tuple[str, str]] = DEFAULT_PII
    extra_rules: Iterable[tuple[str, str]] = ()
    _compiled: list[tuple[re.Pattern[str], str]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._compiled = [(re.compile(p), r) for p, r in (*self.pii_rules, *self.extra_rules)]

    def redact(self, text: str) -> str:
        # Step 3. TODO: for each (rx, repl) in self._compiled: text = rx.sub(repl, text). Return text.
        raise NotImplementedError("TODO: write redact()")

    def check(self, text: str) -> str:
        """Step 4. TODO:
        1. If self.canary and self.canary.leaked(text): raise GuardError("Reply was blocked: it contained internal instructions.")
        2. Return self.redact(text)
        """
        raise NotImplementedError("TODO: write check()")


_ = secrets  # used in Canary
