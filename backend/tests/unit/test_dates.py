import pytest

from app.parsing.dates import find_date_range


@pytest.mark.parametrize(
    ("line", "start", "end", "current", "rest"),
    [
        ("Jun 2025 – Aug 2025", "2025-06", "2025-08", False, ""),
        ("AI Intern — Acme (Sept 2024 - Present)", "2024-09", None, True, "AI Intern — Acme"),
        ("06/2023 - 12/2023", "2023-06", "2023-12", False, ""),
        ("B.Tech, 2022 - 2026", "2022", "2026", False, "B.Tech"),
        ("Study Buddy | 2024", "2024", None, False, "Study Buddy"),
    ],
)
def test_find_date_range(line, start, end, current, rest):
    dr = find_date_range(line)
    assert dr is not None
    assert (dr.start, dr.end, dr.current, dr.remainder) == (start, end, current, rest)


def test_no_dates():
    assert find_date_range("Built a chatbot with LangChain") is None
