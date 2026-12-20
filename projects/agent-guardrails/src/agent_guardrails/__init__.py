"""agent-guardrails: reusable security controls for AI agents."""

from .input_guard import DEFAULT_INJECTION_PATTERNS, GuardError, InputGuard, normalize

__version__ = "0.1.0"
from .untrusted import REMOVED, sanitize, wrap_untrusted
