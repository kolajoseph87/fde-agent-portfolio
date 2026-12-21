"""One result of one check. Every check in this package returns a list of these."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

Status = Literal["pass", "fail", "accepted"]


@dataclass(frozen=True)
class Finding:
    """A single check result.

    status:
      pass     - the rule is met
      fail     - the rule is broken: fix it
      accepted - the rule is broken on purpose, and the reason is written down (an ADR)
    """

    area: str
    rule: str
    title: str
    status: Status
    detail: str = ""
    subject: str = "platform"

    @property
    def ok(self) -> bool:
        return self.status != "fail"

    @property
    def key(self) -> str:
        return f"{self.subject}:{self.rule}"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Finding:
        raw = d.get("status")
        status: Status = "pass" if raw == "pass" else "accepted" if raw == "accepted" else "fail"
        return cls(
            area=str(d.get("area", "")),
            rule=str(d.get("rule", "")),
            title=str(d.get("title", "")),
            status=status,
            detail=str(d.get("detail", "")),
            subject=str(d.get("subject", "platform")),
        )


def result(area: str, rule: str, title: str, ok: bool, detail: str = "", subject: str = "platform") -> Finding:
    """Make a pass or fail finding from a yes/no answer."""
    return Finding(area, rule, title, "pass" if ok else "fail", detail, subject)
