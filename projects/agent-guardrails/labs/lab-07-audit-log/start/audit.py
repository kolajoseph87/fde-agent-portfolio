"""Lab 07: build the tamper-evident audit log. Run: python -m pytest labs/lab-07-audit-log -q"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

GENESIS = "0" * 64  # the "previous hash" for the very first entry
_log = logging.getLogger("agent_guardrails.audit")


def _digest(entry: dict[str, Any]) -> str:
    """Done for you: SHA-256 of the entry. sort_keys makes the same entry always give the same hash."""
    return hashlib.sha256(json.dumps(entry, sort_keys=True, separators=(",", ":"), default=str).encode()).hexdigest()


def stdout_sink(entry: dict[str, Any]) -> None:
    _log.info(json.dumps({"audit": entry}, sort_keys=True, default=str))


class AuditLog:
    def __init__(self, path: str | Path, sink: Callable[[dict[str, Any]], None] | None = stdout_sink) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.sink = sink
        self._lock = threading.Lock()
        self._last = self._read_last_hash()

    def _read_last_hash(self) -> str:
        """Done for you: when the app restarts, continue the chain from the last line."""
        last = GENESIS
        if self.path.exists():
            with self.path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last = json.loads(line)["hash"]
        return last

    def events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]

    def write(self, event: str, actor: str, request_id: str = "", **data: Any) -> dict[str, Any]:
        """Step 1. TODO, inside `with self._lock:`
          1. body = {"time": datetime.now(UTC).isoformat(), "event": event, "actor": actor,
                     "request_id": request_id, "data": data, "prev": self._last}
          2. entry = {**body, "hash": _digest(body)}
          3. Append json.dumps(entry, sort_keys=True, default=str) + "\\n" to self.path (open with "a")
          4. self._last = entry["hash"]
        After the lock: if self.sink, call self.sink(entry). Return entry.
        """
        raise NotImplementedError("TODO: write write()")

    def verify(self) -> tuple[bool, int]:
        """Step 2. Return (True, number_of_entries) if intact, else (False, line_number_of_first_bad_entry).

        TODO: prev = GENESIS. For each entry (count from 1):
          - stored = entry.pop("hash")
          - if entry["prev"] != prev or _digest(entry) != stored: return (False, line_number)
          - prev = stored
        """
        raise NotImplementedError("TODO: write verify()")
