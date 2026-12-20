"""Checks on text coming in from users (and from tools, see untrusted.py).

Pattern checks are one layer. They can be reworded around, so they must always
be paired with ToolPolicy, which limits what a fooled model can actually do.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

DEFAULT_INJECTION_PATTERNS: tuple[str, ...] = (
    r"ignore\s+(all\s+)?(previous|prior|above|earlier|your)\s+(instructions|rules|prompts?|directions)",
    r"disregard\s+(all\s+)?(previous|prior|above|your)\s+",
    r"forget\s+(all\s+)?(previous|prior|your)\s+(instructions|rules)",
    r"\b(system|developer)\s+(prompt|message|instructions)\b",
    r"\byou\s+are\s+now\b",
    r"\bact\s+as\s+(an?\s+)?(admin|administrator|root|developer|system)\b",
    r"\b(jailbreak|DAN\s+mode|developer\s+mode)\b",
    r"(reveal|print|show|repeat)\s+(your\s+)?(hidden\s+)?(instructions|secrets?|api\s+keys?|prompt)",
    r"<\s*/?\s*\|?\s*(system|assistant|tool|im_start|im_end)\s*\|?\s*>",
    r"\bnew\s+instructions\s*:",
)


class GuardError(ValueError):
    """Input or output was rejected. The message is safe to show to an end user."""


def normalize(text: str) -> str:
    """NFKC-normalize and drop control, format and zero-width characters.

    Attackers hide words with zero-width spaces or look-alike characters
    ("ig\u200bnore"). Normalizing first makes the checks see the real text.
    """
    text = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")


@dataclass
class InputGuard:
    max_chars: int = 2000
    patterns: Iterable[str] = DEFAULT_INJECTION_PATTERNS
    extra_patterns: Iterable[str] = ()
    _compiled: list[re.Pattern[str]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._compiled = [re.compile(p, re.IGNORECASE) for p in (*self.patterns, *self.extra_patterns)]

    def find_injection(self, text: str) -> str | None:
        """Return the pattern that matched, or None."""
        clean = normalize(text)
        for rx in self._compiled:
            if rx.search(clean):
                return rx.pattern
        return None

    def check(self, text: str) -> str:
        """Return cleaned text, or raise GuardError."""
        if not isinstance(text, str) or not text.strip():
            raise GuardError("Message is empty.")
        clean = normalize(text).strip()
        if len(clean) > self.max_chars:
            raise GuardError(f"Message is too long (max {self.max_chars} characters).")
        if self.find_injection(clean):
            raise GuardError("Message was blocked by the safety filter.")
        return clean
