"""The tailoring graph end to end, in memory: no database, no LLM."""

from datetime import UTC, datetime
from pathlib import Path

import pytest
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from app.agents.evidence import EvidenceIndex
from app.agents.graph import build_graph, initial_state, route_after_scoring
from app.agents.nodes.critic import bullet_quality, critique_draft
from app.agents.nodes.fact_validator import check_bullet, validate_draft
from app.agents.nodes.review import strip_unsupported
from app.agents.nodes.writer import _LLMBullet, _LLMEntry, _LLMResume, write_with_llm
from app.jd import taxonomy
from app.models.jd import Requirement
from app.models.profile import CareerProfile
from app.models.resume import Bullet, ClaimCheck, ResumeDraft, ResumePlan, ValidationReport

JD = (Path(__file__).parent.parent / "fixtures" / "sample_jd.txt").read_text("utf-8")
NOW = datetime(2026, 11, 26, tzinfo=UTC).isoformat()


def _item(id, type, text, parent_id=None, skills=(), start=None, end=None, data=None, pos=0):
    return {
        "id": id,
        "type": type,
        "text": text,
        "parent_id": parent_id,
        "skills": list(skills),
        "start_date": start,
        "end_date": end,
        "data": data or {},
        "position": pos,
        "source": "manual",
        "created_at": NOW,
        "updated_at": NOW,
    }


PROFILE = {
    "personal": {
        "name": "Priya Sharma",
        "email": "priya@example.com",
        "phone": "+91 98765 43210",
        "location": None,
        "headline": None,
        "links": [],
    },
    "items": [
        _item("skill_py", "skill", "Python", skills=["Python"]),
        _item("skill_lc", "skill", "LangChain", skills=["LangChain"]),
        _item("skill_fa", "skill", "FastAPI", skills=["FastAPI"]),
        _item(
            "edu_1",
            "education",
            "B.Tech Computer Science, NMAM Institute of Technology",
            start="2022-08",
            end="2026-05",
        ),
        _item(
            "proj_sb",
            "project",
            "Study Buddy, a RAG assistant over course notes",
            skills=["Python", "LangChain"],
            start="2025",
            data={"current": True},
        ),
        _item(
            "proj_sb.b1",
            "project_bullet",
            "Built a retrieval-augmented generation pipeline over 200+ PDFs with LangChain",
            parent_id="proj_sb",
            pos=0,
        ),
        _item(
            "proj_sb.b2",
            "project_bullet",
            "Served answers through a FastAPI endpoint used by 150 students",
            parent_id="proj_sb",
            pos=1,
        ),
        _item("proj_old", "project", "Tic-tac-toe game in C", start="2021", end="2021"),
        _item("proj_old.b1", "project_bullet", "Wrote a console game", parent_id="proj_old"),
    ],
}


async def stub_retriever(state):
    """Keyword-only stand-in for the pgvector retriever."""
    profile = CareerProfile.model_validate(PROFILE)
    evidence = {}
    for r in state["requirements"]:
        req = Requirement.model_validate(r)
        hits = []
        for i in profile.items:
            hay = " ".join([i.text, *i.skills])
            if req.category in ("technical_skill", "tool") and any(
                taxonomy.mentions(hay, n) for n in [req.name, *req.aliases]
            ):
                hits.append(
                    {
                        "evidence_id": i.id,
                        "score": 0.75,
                        "snippet": i.text,
                        "item_type": i.type,
                        "keyword_match": True,
                    }
                )
        evidence[req.id] = sorted(hits, key=lambda h: h["evidence_id"])[:3]
    return {"evidence": evidence, "profile": PROFILE, "gaps": {"unembedded_items": 0}}


def _graph():
    return build_graph(retriever=stub_retriever).compile(checkpointer=InMemorySaver())


def _interrupt(result):
    return result["__interrupt__"][0].value


async def test_full_run_with_gap_questions_review_and_approval():
    graph = _graph()
    cfg = {"configurable": {"thread_id": "t1"}}
    res = await graph.ainvoke(initial_state("u", "a", JD, None, []), cfg)

    # 1) pauses with honest questions for the skills the profile lacks
    pause = _interrupt(res)
    assert pause["type"] == "gap_questions"
    asked = {q["name"] for q in pause["questions"]}
    assert {"docker", "aws"} <= asked and "python" not in asked

    # 2) user says no to everything -> continues to a draft and pauses for review
    res = await graph.ainvoke(
        Command(resume=[{"requirement_id": "x", "has_experience": False}]), cfg
    )
    pause = _interrupt(res)
    assert pause["type"] == "review"
    state = (await graph.aget_state(cfg)).values
    draft = ResumeDraft.model_validate(state["draft"])
    assert state["writer_method"] == "extractive"
    assert all(b.evidence_ids for b in draft.bullets())
    titles = [e.title for s in draft.sections for e in s.entries]
    assert (
        titles.index("Study Buddy, a RAG assistant over course notes")
        < titles.index("Tic-tac-toe game in C")
        if "Tic-tac-toe game in C" in titles
        else True
    )
    assert [s.name for s in draft.sections][:2] == ["Education", "Projects"]  # intern layout
    assert "Python" in draft.skills
    assert not ValidationReport.model_validate(state["validation"]).unsupported
    assert 0 <= state["ats"]["total"] <= 100
    assert state["round"] == 1  # extractive output isn't looped

    # 3) user asks for a one-page version -> planner runs again -> review again
    res = await graph.ainvoke(
        Command(resume={"action": "revise", "feedback": "make it one page"}), cfg
    )
    assert _interrupt(res)["type"] == "review"
    state = (await graph.aget_state(cfg)).values
    assert state["plan"]["target_words"] == 450
    assert "make it one page" in state["user_instructions"]

    # 4) approve -> graph ends
    await graph.ainvoke(Command(resume={"action": "approve"}), cfg)
    snap = await graph.aget_state(cfg)
    assert snap.next == () and snap.values["status"] == "approved"


# --- fact validator -------------------------------------------------------------


@pytest.fixture
def idx():
    return EvidenceIndex(CareerProfile.model_validate(PROFILE))


@pytest.mark.parametrize(
    ("text", "ids", "verdict"),
    [
        ("Built a RAG pipeline over 200+ PDFs with LangChain", ["proj_sb.b1"], "supported"),
        ("Built a RAG pipeline over 500 PDFs", ["proj_sb.b1"], "unsupported"),  # inflated number
        ("Deployed the pipeline with Kubernetes", ["proj_sb.b1"], "unsupported"),  # invented tool
        ("Built the API with FastAPI", ["proj_sb.b1"], "partially_supported"),  # skill elsewhere
        ("Built things", ["proj_ghost"], "unsupported"),  # evidence doesn't exist
    ],
)
def test_check_bullet(idx, text, ids, verdict):
    assert check_bullet(Bullet(id="b", text=text, evidence_ids=ids), idx).verdict == verdict


class _FakeStructured:
    def __init__(self, out):
        self.out = out

    async def ainvoke(self, _prompt):
        return self.out


class _FakeLLM:
    def __init__(self, out):
        self.out = out

    def with_structured_output(self, _schema):
        return _FakeStructured(self.out)


async def test_hallucinating_llm_writer_is_caught_and_stripped():
    profile = CareerProfile.model_validate(PROFILE)
    plan = ResumePlan.model_validate(
        {
            "sections": [
                {
                    "name": "Projects",
                    "entries": [
                        {
                            "item_id": "proj_sb",
                            "bullet_ids": ["proj_sb.b1", "proj_sb.b2"],
                            "bullet_budget": 2,
                        }
                    ],
                }
            ],
            "skill_ids": ["skill_py"],
        }
    )
    fake = _FakeLLM(
        _LLMResume(
            entries=[
                _LLMEntry(
                    item_id="proj_sb",
                    bullets=[
                        _LLMBullet(
                            text="Engineered a RAG pipeline over 200+ PDFs using LangChain",
                            evidence_ids=["proj_sb.b1"],
                        ),
                        _LLMBullet(
                            text="Scaled the service on Kubernetes to 10,000 users",
                            evidence_ids=["proj_sb.b2"],
                        ),
                    ],
                )
            ]
        )
    )
    draft = await write_with_llm(fake, profile, plan, [], "AI Engineer Intern", [], [])
    # Titles come from the profile, never the LLM.
    assert draft.sections[0].entries[0].title == "Study Buddy, a RAG assistant over course notes"

    report = await validate_draft(draft, profile, use_llm=False)
    verdicts = {c.bullet_id: c.verdict for c in report.checks}
    assert verdicts == {"proj_sb#0": "supported", "proj_sb#1": "unsupported"}

    cleaned, removed = strip_unsupported(draft, report)
    assert [b.id for b in cleaned.bullets()] == ["proj_sb#0"]
    assert (
        "not in the evidence" in removed[0]["reason"]
        or "not in your profile" in removed[0]["reason"]
    )


# --- critic & routing ----------------------------------------------------------------


def test_bullet_quality():
    good, _ = bullet_quality(
        Bullet(id="1", evidence_ids=["x"], text="Reduced API latency by 40% by caching embeddings")
    )
    weak, issues = bullet_quality(Bullet(id="2", evidence_ids=["x"], text="Responsible for API"))
    assert good == 1.0 and weak == 0.0 and len(issues) == 3


def test_repeated_openers_are_flagged():
    bullets = [
        Bullet(id=str(i), evidence_ids=["x"], text=f"Built thing number {i} for users")
        for i in range(3)
    ]
    draft = ResumeDraft(
        sections=[
            {
                "name": "Projects",
                "entries": [
                    {"item_id": "p", "title": "P", "bullets": [b.model_dump() for b in bullets]}
                ],
            }
        ]
    )
    assert any(n.issue == "Repeated opening verb" for n in critique_draft(draft).notes)


def _route_state(**kw):
    base = {
        "round": 1,
        "max_rounds": 3,
        "writer_method": "llm",
        "target_score": 80,
        "validation": {"checks": []},
        "ats": {"total": 90, "checks": []},
    }
    return {**base, **kw}


def test_route_after_scoring():
    unsupported = {"checks": [ClaimCheck(bullet_id="b", verdict="unsupported").model_dump()]}
    assert route_after_scoring(_route_state()) == "human_review"
    assert route_after_scoring(_route_state(validation=unsupported)) == "resume_writer"
    assert route_after_scoring(_route_state(ats={"total": 50, "checks": []})) == "resume_writer"
    assert route_after_scoring(_route_state(round=3, validation=unsupported)) == "human_review"
    assert (
        route_after_scoring(_route_state(writer_method="extractive", validation=unsupported))
        == "human_review"
    )


async def test_delete_threads_removes_checkpoints():
    import uuid

    from app.agents.cleanup import delete_threads

    graph = _graph()
    tid = uuid.uuid4()
    cfg = {"configurable": {"thread_id": str(tid)}}
    await graph.ainvoke(initial_state("u", "a", JD, None, []), cfg)
    assert (await graph.aget_state(cfg)).values
    await delete_threads(graph, [tid])
    assert not (await graph.aget_state(cfg)).values


def test_psycopg_url_translates_driver_and_ssl():
    from app.agents.runtime import psycopg_url

    url = "postgresql+asyncpg://u:p@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?ssl=require"
    assert psycopg_url(url) == (
        "postgresql://u:p@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?sslmode=require"
    )
    assert psycopg_url("postgresql+asyncpg://u:p@localhost:5433/db") == (
        "postgresql://u:p@localhost:5433/db"
    )


async def test_failed_revision_keeps_previous_ai_draft():
    from app.agents.nodes.writer import resume_writer

    previous = {
        "summary": None,
        "skills": [],
        "sections": [
            {
                "name": "Projects",
                "entries": [
                    {
                        "item_id": "proj_sb",
                        "title": "Study Buddy",
                        "bullets": [
                            {
                                "id": "proj_sb#0",
                                "text": "AI-written line",
                                "evidence_ids": ["proj_sb.b1"],
                                "origin": "ai",
                            }
                        ],
                    }
                ],
            }
        ],
    }

    class Failing:
        def with_structured_output(self, _):
            return self

        async def ainvoke(self, _):
            raise RuntimeError("429 rate limited")

    import app.agents.nodes.writer as writer_mod

    original = writer_mod.get_llm
    writer_mod.get_llm = lambda task: Failing()
    try:
        state = {
            "profile": PROFILE,
            "plan": {"sections": [], "skill_ids": []},
            "requirements": [],
            "evidence": {},
            "jd": {"analysis": {"title": "x"}, "requirements": [], "method": "llm"},
            "round": 1,
            "writer_method": "llm",
            "draft": previous,
        }
        out = await resume_writer(state)
        assert out == {"round": 2, "writer_stalled": True}  # draft untouched

        # After "request changes" (round reset to 0) a failure falls back to extractive.
        out = await resume_writer({**state, "round": 0})
        assert out["writer_method"] == "extractive" and out["writer_stalled"] is False
    finally:
        writer_mod.get_llm = original


def test_route_stops_revising_when_writer_stalled():
    assert (
        route_after_scoring(_route_state(writer_stalled=True, ats={"total": 10, "checks": []}))
        == "human_review"
    )
