"""Security checks for a shared, private Azure platform for AI agents.

Every check reads Azure JSON (from az CLI) and returns Finding objects.
Nothing here calls Azure or changes anything: it only reads and judges.
"""

from agent_platform.findings import Finding

__all__ = ["Finding"]
__version__ = "0.1.0"
