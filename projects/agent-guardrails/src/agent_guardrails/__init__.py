"""agent-guardrails: reusable security controls for AI agents.

    from agent_guardrails import InputGuard, OutputGuard, Canary, ToolPolicy, StrictArgs, AuditLog
"""

from .audit import AuditLog, stdout_sink
from .input_guard import DEFAULT_INJECTION_PATTERNS, GuardError, InputGuard, normalize
from .limits import BudgetExceeded, RateLimiter, StepBudget
from .output_guard import Canary, OutputGuard
from .policy import (
    Approval,
    ApprovalStore,
    CallResult,
    MemoryApprovalStore,
    PolicyError,
    StrictArgs,
    Tool,
    ToolPolicy,
)
from .untrusted import REMOVED, sanitize, wrap_untrusted

__version__ = "0.1.0"

__all__ = [
    "DEFAULT_INJECTION_PATTERNS",
    "REMOVED",
    "Approval",
    "ApprovalStore",
    "AuditLog",
    "BudgetExceeded",
    "CallResult",
    "Canary",
    "GuardError",
    "InputGuard",
    "MemoryApprovalStore",
    "OutputGuard",
    "PolicyError",
    "RateLimiter",
    "StepBudget",
    "StrictArgs",
    "Tool",
    "ToolPolicy",
    "normalize",
    "sanitize",
    "stdout_sink",
    "wrap_untrusted",
]
