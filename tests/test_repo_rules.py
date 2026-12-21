"""Rules for the whole repo.

1. No "#" comments inside copy-and-paste command blocks in the top-level and chapter docs
   (zsh on macOS runs them as commands when pasted).
2. No reference to the outside book or its author anywhere in the repo.
3. No employer names: this portfolio uses public or made-up data only.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKIP = {".git", ".venv", "node_modules", "__pycache__"}
TEXT = {".md", ".py", ".sh", ".yml", ".yaml", ".toml", ".txt", ".json", ".cfg", ".ini"}


def files():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in TEXT and not SKIP.intersection(p.parts):
            yield p


DOCS = sorted([*ROOT.glob("*.md"), *(ROOT / "chapters").rglob("*.md")])
BLOCK = re.compile(r"```(?:bash|sh|zsh)\n(.*?)```", re.S)


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_comments_in_command_blocks(doc):
    for block in BLOCK.findall(doc.read_text(encoding="utf-8")):
        for line in block.splitlines():
            assert not re.match(r"^\s*#", line) and " #" not in line, f"comment in a command block: {line!r}"


# Built from parts so this file does not contain the words it looks for.
BANNED = [
    "".join(["Imran", " ", "Ahmad"]),
    "".join(["Pac", "kt"]),
    "".join(["30 Agents", " Every"]),
    "".join(["SCAN", " Health"]),
]


def test_no_banned_names():
    hits = []
    for p in files():
        text = p.read_text(encoding="utf-8", errors="ignore").lower()
        hits += [f"{p.relative_to(ROOT)}: {word}" for word in BANNED if word.lower() in text]
    assert not hits, hits
