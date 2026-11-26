"""Step 2: normalise extracted text into clean lines."""

import re

BULLET = "•"
_BULLET_CHARS = "•▪●◦‣∙·*–—-➢➤►✓✔"
_BULLET_RE = re.compile(rf"^\s*[{re.escape(_BULLET_CHARS)}]\s+")
_LIGATURES = {"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl", " ": " "}
_PAGE_NO = re.compile(r"^(page\s*)?\d+(\s*(of|/)\s*\d+)?$", re.I)


def clean_lines(text: str) -> list[str]:
    for bad, good in _LIGATURES.items():
        text = text.replace(bad, good)
    # Re-join words hyphenated across a line break: "develop-\nment" -> "development"
    text = re.sub(r"(\w)-\n(?=[a-z])", r"\1", text)

    lines: list[str] = []
    for raw in text.splitlines():
        line = " ".join(raw.split())
        if not line or _PAGE_NO.match(line):
            continue
        if _BULLET_RE.match(line):
            line = f"{BULLET} {_BULLET_RE.sub('', line, count=1)}"
        if line == BULLET:
            continue
        lines.append(line)
    return lines


def is_bullet(line: str) -> bool:
    return line.startswith(f"{BULLET} ")


def strip_bullet(line: str) -> str:
    return line[2:] if is_bullet(line) else line
