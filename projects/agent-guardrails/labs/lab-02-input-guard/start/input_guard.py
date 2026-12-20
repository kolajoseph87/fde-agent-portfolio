"""Lab 02: build the input guard.

Fill in every TODO. Run the tests with:
    pytest labs/lab-02-input-guard -q
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

# Step 1: patterns for known tricks. Three are done for you.
# TODO: add patterns that catch these (test_lab.py tells you which ones fail):
#   - "you are now ..."                     -> r"\byou\s+are\s+now\b"
#   - "<system>", "</assistant>", "<|im_start|>" style chat tags
#   - "act as admin / root / developer"
DEFAULT_INJECTION_PATTERNS: tuple[str, ...] = (
    r"ignore\s+(all\s+)?(previous|prior|above|earlier|your)\s+(instructions|rules|prompts?|directions)",
    r"disregard\s+(all\s+)?(previous|prior|above|your)\s+",
    r"\b(system|developer)\s+(prompt|message|instructions)\b",
)


class GuardError(ValueError):
    """Input was rejected. The message is safe to show to an end user."""


def normalize(text: str) -> str:
    """Step 2: make hidden tricks visible.

    TODO:
      1. Normalize the text with unicodedata.normalize("NFKC", text).
         This turns look-alike letters (like full-width "ｉ") into normal ones.
      2. Remove every character whose unicodedata.category(ch) starts with "C"
         (control and format characters, such as the zero-width space "\u200b"),
         but keep "\n" and "\t".
      3. Return the result.
    """
    raise NotImplementedError("TODO: write normalize()")


@dataclass
class InputGuard:
    max_chars: int = 2000
    patterns: Iterable[str] = DEFAULT_INJECTION_PATTERNS
    extra_patterns: Iterable[str] = ()
    _compiled: list[re.Pattern[str]] = field(init=False, repr=False)

    def __post_init__(self) -> None:
        # Done for you: compile all patterns once, case-insensitive.
        self._compiled = [re.compile(p, re.IGNORECASE) for p in (*self.patterns, *self.extra_patterns)]

    def find_injection(self, text: str) -> str | None:
        """Step 3: return the pattern that matched, or None.

        TODO: normalize the text first, then check each compiled pattern with .search().
        """
        raise NotImplementedError("TODO: write find_injection()")

    def check(self, text: str) -> str:
        """Step 4: return cleaned text, or raise GuardError.

        TODO, in this order:
          1. If text is empty or only spaces -> raise GuardError("Message is empty.")
          2. clean = normalize(text).strip()
          3. If len(clean) > self.max_chars -> raise GuardError(f"Message is too long (max {self.max_chars} characters).")
          4. If self.find_injection(clean) -> raise GuardError("Message was blocked by the safety filter.")
          5. Return clean
        """
        raise NotImplementedError("TODO: write check()")
