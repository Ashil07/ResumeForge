"""Find date ranges like 'Jun 2025 – Aug 2025', '06/2024 - Present', '2021 - 2025'."""

import re
from dataclasses import dataclass

_MONTHS = {
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "may": 5,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "sept": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}
_TOKEN = re.compile(
    r"(?:(?P<mon>jan|feb|mar|apr|may|jun|jul|aug|sept|sep|oct|nov|dec)[a-z]*\.?,?\s*"
    r"|(?P<num>0?[1-9]|1[0-2])\s*/\s*)?"
    r"(?P<year>(?:19|20)\d{2})\b"
    r"|(?P<open>present|current|now|ongoing|till date|to date)\b",
    re.I,
)


@dataclass
class DateRange:
    start: str | None
    end: str | None
    current: bool
    remainder: str  # the line with the dates removed


def _to_partial_date(m: re.Match) -> str:
    year = m.group("year")
    month = None
    if m.group("mon"):
        month = _MONTHS[m.group("mon").lower()[:3]]
    elif m.group("num"):
        month = int(m.group("num"))
    return f"{year}-{month:02d}" if month else year


def find_date_range(line: str) -> DateRange | None:
    tokens = list(_TOKEN.finditer(line))[:2]
    if not tokens or tokens[0].group("open"):
        return None
    start = _to_partial_date(tokens[0])
    end: str | None = None
    current = False
    if len(tokens) == 2:
        if tokens[1].group("open"):
            current = True
        else:
            end = _to_partial_date(tokens[1])
    span_start, span_end = tokens[0].start(), tokens[-1].end()
    remainder = (line[:span_start] + line[span_end:]).strip()
    remainder = re.sub(r"[\s|,–—\-()]+$", "", remainder).strip()
    remainder = re.sub(r"^[\s|,–—\-()]+", "", remainder).strip()
    return DateRange(start=start, end=end, current=current, remainder=remainder)
