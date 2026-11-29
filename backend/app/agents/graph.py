"""The tailoring graph (docs/03-agent-workflow.md).

    jd_analyzer → requirement_extractor → evidence_retriever → gap_analyzer
        ├─(open gaps)→ ask_user_gaps ⏸ ─(new facts)→ evidence_retriever
        └→ resume_planner → resume_writer → critic → fact_validator → ats_scorer
               ↑                 ↑                                        │
               │                 └──── revise (unsupported / low score) ──┤
               └──── user asks for changes ── human_review ⏸ ←────────────┘
                                                   └─(approved)→ END
Renderer + parseability check join in Phase 4.
"""

from langgraph.graph import END, START, StateGraph

from app.agents.nodes.analysis import (
    ask_user_gaps,
    evidence_retriever,
    gap_analyzer,
    jd_analyzer,
    requirement_extractor,
    route_after_answers,
    route_after_gaps,
)
from app.agents.nodes.ats_scorer import ats_scorer
from app.agents.nodes.critic import critic
from app.agents.nodes.fact_validator import fact_validator
from app.agents.nodes.planner import resume_planner
from app.agents.nodes.review import human_review, route_after_review
from app.agents.nodes.writer import resume_writer
from app.agents.state import TailoringState
from app.models.resume import ATSReport, ValidationReport

DEFAULT_MAX_ROUNDS = 3
DEFAULT_TARGET_SCORE = 80


def route_after_scoring(state: TailoringState) -> str:
    if state.get("round", 0) >= state.get("max_rounds", DEFAULT_MAX_ROUNDS):
        return "human_review"
    if state.get("writer_method") != "llm":
        return "human_review"  # extractive output can't be improved by another round
    if state.get("writer_stalled"):
        return "human_review"  # the AI couldn't revise (rate limit, outage): don't retry blindly
    if ValidationReport.model_validate(state["validation"]).unsupported:
        return "resume_writer"  # truth problems are always fixed first
    if ATSReport.model_validate(state["ats"]).total < state.get(
        "target_score", DEFAULT_TARGET_SCORE
    ):
        return "resume_writer"
    return "human_review"


def build_graph(retriever=evidence_retriever) -> StateGraph:
    """`retriever` is injectable so tests can run the whole graph without a database."""
    g = StateGraph(TailoringState)
    g.add_node("jd_analyzer", jd_analyzer)
    g.add_node("requirement_extractor", requirement_extractor)
    g.add_node("evidence_retriever", retriever)
    g.add_node("gap_analyzer", gap_analyzer)
    g.add_node("ask_user_gaps", ask_user_gaps)
    g.add_node("resume_planner", resume_planner)
    g.add_node("resume_writer", resume_writer)
    g.add_node("critic", critic)
    g.add_node("fact_validator", fact_validator)
    g.add_node("ats_scorer", ats_scorer)
    g.add_node("human_review", human_review)

    g.add_edge(START, "jd_analyzer")
    g.add_edge("jd_analyzer", "requirement_extractor")
    g.add_edge("requirement_extractor", "evidence_retriever")
    g.add_edge("evidence_retriever", "gap_analyzer")
    g.add_conditional_edges("gap_analyzer", route_after_gaps, ["ask_user_gaps", "resume_planner"])
    g.add_conditional_edges(
        "ask_user_gaps", route_after_answers, ["evidence_retriever", "resume_planner"]
    )
    g.add_edge("resume_planner", "resume_writer")
    g.add_edge("resume_writer", "critic")
    g.add_edge("critic", "fact_validator")
    g.add_edge("fact_validator", "ats_scorer")
    g.add_conditional_edges("ats_scorer", route_after_scoring, ["resume_writer", "human_review"])
    g.add_conditional_edges(
        "human_review", route_after_review, {"end": END, "resume_planner": "resume_planner"}
    )
    return g


def initial_state(
    user_id: str,
    application_id: str,
    jd_text: str,
    jd: dict | None,
    instructions: list[str],
    max_rounds: int = DEFAULT_MAX_ROUNDS,
    target_score: int = DEFAULT_TARGET_SCORE,
) -> TailoringState:
    state: TailoringState = {
        "user_id": user_id,
        "application_id": application_id,
        "jd_text": jd_text,
        "user_instructions": instructions,
        "round": 0,
        "max_rounds": max_rounds,
        "target_score": target_score,
        "gaps_asked": False,
        "status": "running",
    }
    if jd:
        state["jd"] = jd
    return state
