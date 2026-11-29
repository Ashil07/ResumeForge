from pathlib import Path

import pytest

from app.jd import taxonomy
from app.jd.analyzer import analyze_jd
from app.jd.requirements import extract_requirements
from app.jd.rules import analyze
from app.models.jd import JDAnalysis

JD = (Path(__file__).parent.parent / "fixtures" / "sample_jd.txt").read_text("utf-8")


@pytest.mark.parametrize(
    ("raw", "canon"),
    [
        ("JS", "javascript"),
        ("Postgres", "postgresql"),
        ("ML", "machine learning"),
        ("React.js", "react"),
        (" Docker ", "docker"),
        ("Some New Tool", "some new tool"),
    ],
)
def test_canonical(raw, canon):
    assert taxonomy.canonical(raw) == canon


def test_find_mentions_prefers_longest_alias_and_skips_ambiguous_words():
    found = [
        m.skill
        for m in taxonomy.find_mentions(
            "Retrieval-augmented generation with Node.js; go to the shell. C is fun."
        )
    ]
    assert found == ["rag", "node.js"]


def test_mentions_uses_aliases():
    assert taxonomy.mentions("Deployed with k8s", "kubernetes")
    assert not taxonomy.mentions("Deployed with Render", "kubernetes")


def test_rules_analyze_sample_jd():
    analysis, counts = analyze(JD)
    assert analysis.title == "AI Engineer Intern"
    assert analysis.seniority == "intern"
    assert {
        "python",
        "langchain",
        "langgraph",
        "embeddings",
        "vector databases",
        "rag",
        "fastapi",
        "rest api",
    } <= set(analysis.required_skills)
    assert {"docker", "postgresql", "aws"} <= set(analysis.preferred_skills)
    # boilerplate ("About us" mentions Kubernetes, Benefits) is ignored
    assert "kubernetes" not in analysis.required_skills + analysis.preferred_skills
    assert any("B.Tech" in q for q in analysis.qualifications)
    assert len(analysis.responsibilities) == 3
    assert counts["python"] >= 2


def test_extract_requirements_weights_and_alternatives():
    analysis = JDAnalysis(
        title="x",
        required_skills=["Python", "LangChain or LangGraph", "python"],
        preferred_skills=["Docker", "Python"],
        qualifications=["B.Tech in CS"],
    )
    reqs = extract_requirements(analysis, {"python": 4})
    by_name = {r.name: r for r in reqs}
    assert by_name["python"].priority == "required"
    assert by_name["python"].weight == 1.2  # mentioned 3+ times
    assert by_name["langchain"].aliases == ["langgraph"]
    assert by_name["docker"].weight == 0.5
    assert by_name["B.Tech in CS"].category == "qualification"
    assert [r.id for r in reqs] == [f"r{i}" for i in range(1, len(reqs) + 1)]
    assert sum(1 for r in reqs if r.name == "python") == 1


async def test_analyze_jd_without_llm_uses_rules():
    result = await analyze_jd(JD)
    assert result.method == "rules"
    names = {r.name for r in result.requirements}
    assert {"python", "rag", "docker"} <= names


def test_merge_rule_skills_adds_only_what_the_llm_missed():
    from app.jd.analyzer import merge_rule_skills

    llm = JDAnalysis(
        title="x", required_skills=["Python", "LangChain or LangGraph"], preferred_skills=["Docker"]
    )
    found = JDAnalysis(
        title="x",
        required_skills=["python", "rag", "fastapi", "langgraph"],
        preferred_skills=["docker", "aws"],
    )
    merged = merge_rule_skills(llm, found)
    assert merged.required_skills == ["Python", "LangChain or LangGraph", "rag", "fastapi"]
    assert merged.preferred_skills == ["Docker", "aws"]
    assert merge_rule_skills(merged, found) == merged  # idempotent


async def test_analyze_jd_with_llm_merges_rule_skills(monkeypatch):
    from app.jd import analyzer

    class FakeStructured:
        async def ainvoke(self, _):
            return JDAnalysis(title="AI Engineer Intern", required_skills=["Python"])

    class FakeLLM:
        def with_structured_output(self, _):
            return FakeStructured()

    monkeypatch.setattr(analyzer, "get_llm", lambda task: FakeLLM())
    result = await analyzer.analyze_jd(JD)
    names = {r.name for r in result.requirements}
    assert result.method == "llm"
    assert {"python", "rag", "fastapi", "docker"} <= names
