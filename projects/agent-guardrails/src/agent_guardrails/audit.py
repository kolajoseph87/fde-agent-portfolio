"""Tamper-evident, append-only audit log.

Each entry holds the SHA-256 of the entry before it, so editing or deleting any
line breaks the chain. verify() reports the first bad line. Every entry is also
sent to an optional sink (for example stdout, which Azure Log Analytics collects),
so a second copy exists outside the app.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

GENESIS = "0" * 64
_log = logging.getLogger("agent_guardrails.audit")


def _digest(entry: dict[str, Any]) -> str:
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
        last = GENESIS
        if self.path.exists():
            with self.path.open(encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        last = json.loads(line)["hash"]
        return last

    def write(self, event: str, actor: str, request_id: str = "", **data: Any) -> dict[str, Any]:
        with self._lock:
            body: dict[str, Any] = {
                "time": datetime.now(UTC).isoformat(),
                "event": event,
                "actor": actor,
                "request_id": request_id,
                "data": data,
                "prev": self._last,
            }
            entry = {**body, "hash": _digest(body)}
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, sort_keys=True, default=str) + "\n")
            self._last = entry["hash"]
        if self.sink:
            self.sink(entry)
        return entry

    def events(self) -> list[dict[str, Any]]:
        if not self.path.exists():
            return []
        with self.path.open(encoding="utf-8") as f:
            return [json.loads(x) for x in f if x.strip()]

    def verify(self) -> tuple[bool, int]:
        """(True, entries_checked) if intact, else (False, line_number_of_first_bad_entry)."""
        prev = GENESIS
        n = 0
        for n, entry in enumerate(self.events(), start=1):
            stored = entry.pop("hash", None)
            if entry.get("prev") != prev or _digest(entry) != stored:
                return False, n
            prev = stored
        return True, n
