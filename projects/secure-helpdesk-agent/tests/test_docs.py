"""Course rules: copy-paste command blocks have no # comments (zsh on macOS runs them as commands)."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DOCS = sorted([*ROOT.glob("*.md"), *(ROOT / "course").glob("*.md"), *(ROOT / "labs").glob("*.md"), *(ROOT / "docs").rglob("*.md")])
BLOCK = re.compile(r"```(?:bash|sh|zsh)\n(.*?)```", re.S)


@pytest.mark.parametrize("doc", DOCS, ids=lambda p: str(p.relative_to(ROOT)))
def test_no_comments_in_command_blocks(doc):
    for block in BLOCK.findall(doc.read_text(encoding="utf-8")):
        for line in block.splitlines():
            assert not re.match(r"^\s*#", line) and " #" not in line, f"comment in a command block: {line!r}"


def test_every_lesson_has_the_seven_steps():
    for lesson in sorted((ROOT / "course").glob("[0-9][0-9]-*.md")):
        if lesson.name.startswith("00"):
            continue
        text = lesson.read_text(encoding="utf-8")
        for step in ("## 1. Learn", "## 2. Build", "## 3. Test", "## 4. Attack", "## 5. Secure it", "## 6. FDE angle", "## 7. Quick check"):
            assert step in text, f"{lesson.name} is missing {step}"
