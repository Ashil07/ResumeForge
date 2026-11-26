from datetime import date

from app.db.tables import ProfileItemRow
from app.models.gaps import EvidenceHit
from app.models.jd import Requirement
from app.rag.gaps import MATCH, PARTIAL, analyze_gaps, label_for
from app.rag.retriever import Candidate, query_text, rank

TODAY = date(2026, 11, 26)


def _req(name, category="tool", priority="required", weight=1.0, aliases=None):
    return Requirement(
        id=f"r_{name}",
        name=name,
        aliases=aliases or [],
        priority=priority,
        category=category,
        weight=weight,
    )


def _item(id, text, type="project", skills=None, end=None, parent_id=None, data=None):
    return ProfileItemRow(
        id=id,
        type=type,
        text=text,
        skills=skills or [],
        end_date=end,
        start_date=None,
        parent_id=parent_id,
        data=data or {},
    )


def test_query_text_expands_aliases():
    q = query_text(_req("rag", "technical_skill"))
    assert q.startswith("Experience using rag") and "retrieval-augmented generation" in q


def test_keyword_mention_is_at_least_a_match_even_without_embedding():
    item = _item("proj_1", "Deployed the API with Docker Compose", end="2020")
    (hit,) = rank(_req("docker"), [Candidate(item, None, 0.0)], TODAY)
    assert hit.keyword_match and hit.score >= MATCH


def test_alias_counts_as_keyword():
    item = _item("proj_1", "Shipped on k8s")
    (hit,) = rank(_req("kubernetes"), [Candidate(item, None, 0.1)], TODAY)
    assert hit.keyword_match


def test_semantic_only_hit_and_recency_boost_and_ordering():
    old = _item("a", "Ran services in containers", end="2019")
    new = _item("b", "Ran services in containers", data={"current": True})
    far = _item("c", "Won a chess tournament")
    hits = rank(
        _req("docker"),
        [Candidate(old, None, 0.5), Candidate(new, None, 0.5), Candidate(far, None, 0.05)],
        TODAY,
    )
    assert [h.evidence_id for h in hits] == ["b", "a"]  # chess dropped (< MIN_SCORE)
    assert hits[0].score > hits[1].score
    assert not hits[0].keyword_match


def test_bullet_inherits_parent_recency_and_context():
    parent = _item("proj_1", "Study Buddy", data={"current": True})
    bullet = _item("proj_1.b1", "Indexed notes", type="project_bullet", parent_id="proj_1")
    (hit,) = rank(_req("rag", "technical_skill"), [Candidate(bullet, parent, 0.5)], TODAY)
    assert hit.score == 0.53 and hit.snippet.startswith("[Project: Study Buddy]")


def test_qualifications_are_semantic_only():
    item = _item("edu_1", "B.Tech docker", type="education")
    hits = rank(_req("B.Tech in CS", "qualification"), [Candidate(item, None, 0.3)], TODAY)
    assert not hits[0].keyword_match


def test_labels():
    assert label_for(MATCH) == "matched"
    assert label_for(PARTIAL) == "partial"
    assert label_for(PARTIAL - 0.01) == "missing"


def test_analyze_gaps_fit_and_questions():
    reqs = [_req("python"), _req("docker"), _req("aws", priority="preferred", weight=0.5)]
    ev = {
        "r_python": [EvidenceHit(evidence_id="s1", score=0.8, snippet="", item_type="skill")],
        "r_docker": [EvidenceHit(evidence_id="p1", score=0.5, snippet="", item_type="project")],
    }
    report = analyze_gaps(reqs, ev)
    labels = {i.requirement.name: i.label for i in report.items}
    assert labels == {"python": "matched", "docker": "partial", "aws": "missing"}
    # (1.0 + 0.5) / 2.5 = 60%
    assert report.fit_percent == 60
    (aws,) = [i for i in report.items if i.label == "missing"]
    assert "aws" in aws.question and aws.evidence == []
    assert (report.matched, report.partial, report.missing) == (1, 1, 1)


def test_ambiguous_alias_is_not_an_explicit_mention():
    item = _item("p", "Wrote unit testing for agents")
    hits = rank(_req("ai agents", "technical_skill"), [Candidate(item, None, 0.3)], TODAY)
    assert not hits[0].keyword_match
