"""Nodes 1–5: jd_analyzer, requirement_extractor, evidence_retriever, gap_analyzer,
ask_user_gaps. Thin wrappers around the Phase 2 functions."""

import uuid

from langchain_core.runnables import RunnableConfig
from langgraph.types import interrupt

from app.agents.deps import deps_of
from app.agents.state import TailoringState
from app.jd.analyzer import analyze_jd
from app.models.gaps import GapReport
from app.models.jd import JDResult, Requirement
from app.rag.gaps import analyze_gaps
from app.rag.indexer import embed_missing
from app.rag.retriever import retrieve
from app.services.profile import ProfileService


async def jd_analyzer(state: TailoringState) -> TailoringState:
    if state.get("jd"):  # already analysed on the Job Analysis page
        return {}
    result = await analyze_jd(state["jd_text"])
    return {"jd": result.model_dump(mode="json")}


async def requirement_extractor(state: TailoringState) -> TailoringState:
    # analyze_jd already ran the deterministic extractor; expose its output as its own
    # step so the checklist is visible (and testable) in the graph.
    jd = JDResult.model_validate(state["jd"])
    return {"requirements": [r.model_dump(mode="json") for r in jd.requirements]}


async def evidence_retriever(state: TailoringState, config: RunnableConfig) -> TailoringState:
    deps = deps_of(config)
    reqs = [Requirement.model_validate(r) for r in state["requirements"]]
    async with deps.sessionmaker() as session:
        await embed_missing(session, deps.user_id)
        await session.commit()
        evidence, unembedded = await retrieve(session, deps.user_id, reqs)
        profile = await ProfileService(session).get_profile(deps.user_id)
    return {
        "evidence": {k: [h.model_dump(mode="json") for h in v] for k, v in evidence.items()},
        "profile": profile.model_dump(mode="json"),
        "gaps": {"unembedded_items": unembedded},
    }


async def gap_analyzer(state: TailoringState) -> TailoringState:
    from app.models.gaps import EvidenceHit

    reqs = [Requirement.model_validate(r) for r in state["requirements"]]
    evidence = {k: [EvidenceHit.model_validate(h) for h in v] for k, v in state["evidence"].items()}
    unembedded = (state.get("gaps") or {}).get("unembedded_items", 0)
    return {"gaps": analyze_gaps(reqs, evidence, unembedded).model_dump(mode="json")}


def missing_questions(state: TailoringState) -> list[dict]:
    gaps = GapReport.model_validate(state["gaps"])
    return [
        {
            "requirement_id": g.requirement.id,
            "name": g.requirement.name,
            "priority": g.requirement.priority,
            "question": g.question,
        }
        for g in gaps.items
        if g.label == "missing"
        and g.question
        and g.requirement.category in ("technical_skill", "tool", "soft_skill")
    ]


async def ask_user_gaps(state: TailoringState) -> TailoringState:
    """Human-in-the-loop: pause until the user answers the gap questions.

    The API saves "yes" answers as profile items (source=gap_answer) *before*
    resuming, so this node never writes to the profile itself (ADR 0004).
    """
    answers = interrupt({"type": "gap_questions", "questions": missing_questions(state)})
    return {"gap_answers": answers or [], "gaps_asked": True}


def route_after_gaps(state: TailoringState) -> str:
    if not state.get("gaps_asked") and missing_questions(state):
        return "ask_user_gaps"
    return "resume_planner"


def route_after_answers(state: TailoringState) -> str:
    added = any(a.get("has_experience") for a in state.get("gap_answers", []))
    return "evidence_retriever" if added else "resume_planner"


def new_run_id() -> str:
    return str(uuid.uuid4())
