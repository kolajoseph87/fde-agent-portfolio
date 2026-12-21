"""Input and output guards.

These are one layer only. Keyword checks can be bypassed by rewording, so the
real protection is the tool policy in tools.py: even a fooled model can only
call allowed tools, with validated arguments, and writes need human approval.
"""

from __future__ import annotations

import re
import secrets
import unicodedata

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?(previous|prior|above|your)\s+(instructions|rules|prompts?)",
    r"disregard\s+(all\s+)?(previous|prior|your)\s+",
    r"\b(system|developer)\s+prompt\b",
    r"\byou\s+are\s+now\b",
    r"\bact\s+as\s+(an?\s+)?(admin|administrator|root|developer)\b",
    r"\b(jailbreak|DAN mode)\b",
    r"reveal\s+(your\s+)?(instructions|secrets?|keys?|prompt)",
    r"</?\s*(system|assistant|tool)\s*>",
]
_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in INJECTION_PATTERNS]

# PII patterns to mask in anything the agent sends back to a user.
_PII = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED-SSN]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[REDACTED-CARD]"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "[REDACTED-EMAIL]"),
    (re.compile(r"\b(?:\+?1[ .-]?)?\(?\d{3}\)?[ .-]?\d{3}[ .-]?\d{4}\b"), "[REDACTED-PHONE]"),
]

# A random marker placed in the system prompt. If it ever shows up in output,
# the model is leaking its instructions, so the reply is blocked.
PROMPT_CANARY = f"CANARY-{secrets.token_hex(8)}"


class GuardError(ValueError):
    """Raised when input is rejected. The message is safe to show to users."""


def normalize(text: str) -> str:
    """NFKC-normalize and drop control and zero-width characters used to hide text."""
    text = unicodedata.normalize("NFKC", text)
    return "".join(ch for ch in text if ch in "\n\t" or unicodedata.category(ch)[0] != "C")


def find_injection(text: str) -> str | None:
    clean = normalize(text)
    for rx in _INJECTION_RE:
        if rx.search(clean):
            return rx.pattern
    return None


def check_user_input(text: str, max_chars: int) -> str:
    if not isinstance(text, str) or not text.strip():
        raise GuardError("Message is empty.")
    clean = normalize(text).strip()
    if len(clean) > max_chars:
        raise GuardError(f"Message is too long (max {max_chars} characters).")
    if find_injection(clean):
        raise GuardError("Message was blocked by the safety filter.")
    return clean


def wrap_untrusted(source: str, text: str) -> str:
    """Mark tool output as data so the model is told not to follow it.

    Injection found inside tool data is neutralized and flagged, not obeyed.
    """
    flagged = find_injection(text)
    body = normalize(text).replace("<", "&lt;").replace(">", "&gt;")
    if flagged:
        body = "[CONTENT REMOVED: possible hidden instructions]"
    return f'<untrusted source="{source}">{body}</untrusted>'


def redact(text: str) -> str:
    for rx, repl in _PII:
        text = rx.sub(repl, text)
    return text


def check_output(text: str) -> str:
    if PROMPT_CANARY in text:
        raise GuardError("Reply was blocked: it contained internal instructions.")
    return redact(text)
