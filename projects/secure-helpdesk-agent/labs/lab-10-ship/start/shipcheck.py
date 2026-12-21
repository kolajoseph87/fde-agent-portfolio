"""LAB START FILE. Fill in every TODO, then run this lab's tests.
The answer is in app/shipcheck.py.

Ship checks: is the container built safely?

    python -m app.shipcheck Dockerfile ../.dockerignore

SHIP-1  runs as a numeric non-root user (a break-out starts with fewer rights)
SHIP-2  every base image has a fixed tag or digest, never "latest" (builds you can repeat)
SHIP-3  no ADD from a URL (it downloads code at build time without a checksum; use COPY)
SHIP-4  no secret in ENV or ARG (they stay in the image layers for anyone who pulls it)
SHIP-5  has a HEALTHCHECK (the platform can see when it is broken)
SHIP-6  the build context is an allow-list: .dockerignore starts with "*" (deny by default)
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

SECRET_WORDS = ("KEY", "SECRET", "TOKEN", "PASSWORD", "PASSWD", "CREDENTIAL", "CONNECTION")


@dataclass(frozen=True)
class Check:
    rule: str
    title: str
    ok: bool
    detail: str = ""


def _instructions(text: str) -> list[tuple[str, str]]:
    """Join continued lines, drop comments, return (INSTRUCTION, rest)."""
    joined = re.sub(r"\\\n", " ", text)
    out = []
    for line in joined.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        word, _, rest = line.partition(" ")
        out.append((word.upper(), rest.strip()))
    return out


def check_dockerfile(text: str) -> list[Check]:
    ins = _instructions(text)
    users = [rest for word, rest in ins if word == "USER"]
    last_user = users[-1].split(":")[0] if users else ""
    images = [rest.split()[0] for word, rest in ins if word == "FROM" and rest]
    stage_names = {rest.split()[-1].lower() for word, rest in ins if word == "FROM" and " as " in rest.lower()}
    bad_images = [
        img for img in images
        if img.lower() not in stage_names and ("@sha256:" not in img and (":" not in img.split("/")[-1] or img.endswith(":latest")))
    ]
    add_urls = [rest for word, rest in ins if word == "ADD" and re.search(r"https?://", rest)]
    secret_vars = []
    for word, rest in ins:
        if word in ("ENV", "ARG"):
            for name in re.findall(r"([A-Za-z_][A-Za-z0-9_]*)\s*=", rest) or [rest.split()[0] if rest else ""]:
                if any(w in name.upper() for w in SECRET_WORDS):
                    secret_vars.append(name)
    return [
        Check("SHIP-1", "Runs as a numeric non-root user", last_user.isdigit() and last_user != "0", f"USER {last_user or '(none)'}"),
        Check("SHIP-2", "Base images have a fixed tag or digest", bool(images) and not bad_images, ", ".join(bad_images) or "ok"),
        Check("SHIP-3", "No ADD from a URL", not add_urls, f"{len(add_urls)} found"),
        Check("SHIP-4", "No secret in ENV or ARG", not secret_vars, ", ".join(secret_vars) or "none"),
        Check("SHIP-5", "Has a HEALTHCHECK", any(word == "HEALTHCHECK" for word, _ in ins)),
    ]


def check_dockerignore(text: str) -> list[Check]:
    # TODO: ignore empty lines and lines that start with #
    # TODO: ok only if the first remaining line is exactly *
    # TODO: return [Check('SHIP-6', 'Build context is an allow-list (starts with *)', ok, first line or 'empty')]
    raise NotImplementedError("TODO: write check_dockerignore()")


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if len(args) != 2:
        print("usage: python -m app.shipcheck <Dockerfile> <.dockerignore>")
        return 2
    checks = check_dockerfile(Path(args[0]).read_text(encoding="utf-8")) + check_dockerignore(Path(args[1]).read_text(encoding="utf-8"))
    for c in checks:
        print(f"[{'PASS' if c.ok else 'FAIL'}] {c.rule} {c.title}{' (' + c.detail + ')' if c.detail else ''}")
    return 0 if all(c.ok for c in checks) else 1


if __name__ == "__main__":
    sys.exit(main())
