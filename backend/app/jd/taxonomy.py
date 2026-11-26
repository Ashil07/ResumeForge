"""Skill taxonomy: normalise skill names and find skill mentions in text."""

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

_DATA = Path(__file__).with_name("skills.json")

# Single letters / words too ambiguous to match inside running text.
_TEXT_MATCH_STOPLIST = {
    "c",
    "r",
    "go",
    "next",
    "node",
    "shell",
    "ts",
    "tf",
    "py",
    "cv",
    "dl",
    "rest",
    "agents",
    "testing",
    "spring",
    "containers",
    "github",
    "gitlab",
    "gpt",
    "transformers",
    "algorithms",
    "data structures",
}


@dataclass(frozen=True)
class Skill:
    name: str
    category: str
    aliases: tuple[str, ...]


def _key(term: str) -> str:
    return " ".join(term.lower().strip(" .,;:()").split())


@lru_cache
def load() -> tuple[dict[str, Skill], dict[str, str]]:
    raw = json.loads(_DATA.read_text(encoding="utf-8"))["skills"]
    skills: dict[str, Skill] = {}
    lookup: dict[str, str] = {}
    for name, spec in raw.items():
        skill = Skill(name=name, category=spec["category"], aliases=tuple(spec["aliases"]))
        skills[name] = skill
        for term in (name, *skill.aliases):
            lookup[_key(term)] = name
    return skills, lookup


def canonical(term: str) -> str:
    """'JS' -> 'javascript'. Unknown terms are returned lower-cased and trimmed."""
    _, lookup = load()
    k = _key(term)
    return lookup.get(k, k)


def category_of(name: str) -> str | None:
    skills, _ = load()
    s = skills.get(name)
    return s.category if s else None


def aliases_of(name: str) -> tuple[str, ...]:
    skills, _ = load()
    s = skills.get(name)
    return s.aliases if s else ()


@lru_cache
def _matcher() -> re.Pattern[str]:
    _, lookup = load()
    terms = sorted((t for t in lookup if t not in _TEXT_MATCH_STOPLIST), key=len, reverse=True)
    alternation = "|".join(re.escape(t) for t in terms)
    return re.compile(rf"(?<![\w+#.])(?:{alternation})(?![\w+#])", re.I)


@dataclass(frozen=True)
class Mention:
    skill: str
    start: int
    end: int


def find_mentions(text: str) -> list[Mention]:
    """All taxonomy skills mentioned in text, in order (longest alias wins)."""
    _, lookup = load()
    out = []
    for m in _matcher().finditer(text):
        out.append(Mention(skill=lookup[_key(m.group(0))], start=m.start(), end=m.end()))
    return out


def mentions(text: str, skill: str) -> bool:
    """Does `text` mention canonical `skill` (by name or any alias)?"""
    # Ambiguous aliases ("testing", "agents") never count as an explicit mention:
    # a keyword match must be unambiguous evidence (truthfulness, ADR 0004).
    terms = [skill, *(a for a in aliases_of(skill) if a not in _TEXT_MATCH_STOPLIST)]
    return any(re.search(rf"(?<![\w+#.]){re.escape(t)}(?![\w+#])", text, re.I) for t in terms if t)
