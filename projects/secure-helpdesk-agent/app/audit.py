"""Tamper-evident audit log.

Each entry stores the SHA-256 hash of the entry before it. Changing or deleting
any line breaks the chain, and verify() reports where. Entries are also written
to stdout as JSON so the platform (Azure Log Analytics) keeps a copy.
"""

from __future__ import annotations

import hashlib
import json
import logging
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

logger = logging.getLogger("audit")
GENESIS = "0" * 64


def _digest(entry: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(entry, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


class AuditLog:
    def __init__(self, path: str) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._last = self._read_last_hash()

    def _read_last_hash(self) -> str:
        if not self.path.exists():
            return GENESIS
        last = GENESIS
        with self.path.open(encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = json.loads(line)["hash"]
        return last

    def write(self, event: str, actor: str, request_id: str, data: dict[str, Any]) -> None:
        with self._lock:
            body = {
                "time": datetime.now(UTC).isoformat(),
                "event": event,
                "actor": actor,
                "request_id": request_id,
                "data": data,
                "prev": self._last,
            }
            entry = {**body, "hash": _digest(body)}
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(entry, sort_keys=True) + "\n")
            self._last = entry["hash"]
        logger.info(json.dumps({"audit": entry}, sort_keys=True))

    def verify(self) -> tuple[bool, int]:
        """Return (ok, line_number_of_first_bad_entry or count_of_entries)."""
        prev = GENESIS
        count = 0
        if not self.path.exists():
            return True, 0
        with self.path.open(encoding="utf-8") as f:
            for count, line in enumerate((ln for ln in f if ln.strip()), start=1):
                entry = json.loads(line)
                stored = entry.pop("hash")
                if entry.get("prev") != prev or _digest(entry) != stored:
                    return False, count
                prev = stored
        return True, count
