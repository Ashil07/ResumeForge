from pathlib import Path

from app.jd.mentions import find_mentions
from app.jd.requirements import extract_requirements
from app.jd.rules import analyze

JD = (Path(__file__).parent.parent / "fixtures" / "sample_jd.txt").read_text("utf-8")


def test_mentions_cover_skills_aliases_and_qualifications():
    analysis, counts = analyze(JD)
    reqs = extract_requirements(analysis, counts)
    by_id = {r.id: r for r in reqs}
    spans = find_mentions(JD, reqs)
    found = {(JD[s.start : s.end].lower(), by_id[s.requirement_id].name) for s in spans}
    assert ("postgresql", "postgresql") in found
    assert ("retrieval-augmented generation", "rag") in found  # alias via taxonomy
    assert any(
        name.startswith("pursuing a b.tech") for _, name in {(t, n.lower()) for t, n in found}
    )
    # sorted and non-overlapping
    assert all(a.end <= b.start for a, b in zip(spans, spans[1:], strict=False))


def test_unknown_skill_is_matched_literally():
    from app.models.jd import Requirement

    req = Requirement(
        id="r1",
        name="quantum annealing",
        priority="required",
        category="technical_skill",
        weight=1.0,
    )
    (span,) = find_mentions("Experience with Quantum Annealing is required.", [req])
    assert span.requirement_id == "r1" and span.end - span.start == len("quantum annealing")
