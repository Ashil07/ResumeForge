"""Node 7: resume_writer.

Two modes:
  - "llm": rewrites the planned bullets in the job's language. It only writes
    bullet text and the summary; titles, dates, contact details and the skills
    list are copied from the profile in code, so the LLM can't alter them.
  - "extractive" (no LLM configured): uses the user's own bullets verbatim, in
    the planned order. It can't hallucinate, but it doesn't rephrase either.
Every bullet carries evidence_ids (ADR 0004).
"""

import json
import logging
from pathlib import Path

from pydantic import BaseModel, Field

from app.agents.evidence import EvidenceIndex, format_dates
from app.agents.state import TailoringState
from app.core.logging import log_failure
from app.jd import taxonomy
from app.llm.factory import get_llm
from app.models.gaps import EvidenceHit
from app.models.jd import JDResult, Requirement
from app.models.profile import CareerProfile
from app.models.resume import (
    ATSReport,
    Bullet,
    Critique,
    ResumeDraft,
    ResumeEntry,
    ResumePlan,
    ResumeSection,
    ValidationReport,
)

log = logging.getLogger(__name__)
PROMPT = (Path(__file__).parents[1] / "prompts" / "resume_writer.v1.md").read_text("utf-8")


# --- LLM output schema (only the parts the LLM may write) -----------------------


class _LLMBullet(BaseModel):
    text: str
    evidence_ids: list[str] = Field(min_length=1)
    requirements_covered: list[str] = []


class _LLMEntry(BaseModel):
    item_id: str
    bullets: list[_LLMBullet]


class _LLMResume(BaseModel):
    summary: _LLMBullet | None = None
    entries: list[_LLMEntry]


# --- shared assembly ------------------------------------------------------------


def _covered(text: str, reqs: list[Requirement]) -> list[str]:
    return [r.id for r in reqs if any(taxonomy.mentions(text, n) for n in [r.name, *r.aliases])]


def _skeleton(profile: CareerProfile, plan: ResumePlan) -> ResumeDraft:
    idx = EvidenceIndex(profile)
    p = profile.personal
    contact = [c for c in (p.email, p.phone, p.location) if c] + [link.url for link in p.links]
    return ResumeDraft(
        name=p.name,
        contact=contact,
        skills=[idx.items[s].text for s in plan.skill_ids if s in idx.items],
        skill_evidence_ids=[s for s in plan.skill_ids if s in idx.items],
    )


def _extractive_summary(
    profile: CareerProfile, reqs: list[Requirement], evidence: dict[str, list[EvidenceHit]]
) -> Bullet | None:
    if profile.personal.headline:
        return Bullet(
            id="summary",
            text=profile.personal.headline,
            evidence_ids=["personal:headline"],
            origin="extractive",
        )
    strong = [
        (r, evidence[r.id][0])
        for r in reqs
        if evidence.get(r.id)
        and evidence[r.id][0].score >= 0.6
        and r.category in ("technical_skill", "tool")
    ][:5]
    if not strong:
        return None
    names = [r.name for r, _ in strong]
    listed = ", ".join(names[:-1]) + (f" and {names[-1]}" if len(names) > 1 else names[0])
    return Bullet(
        id="summary",
        text=f"Hands-on experience with {listed}, demonstrated in the projects and roles below.",
        evidence_ids=list(dict.fromkeys(h.evidence_id for _, h in strong)),
        requirements_covered=[r.id for r, _ in strong],
        origin="extractive",
    )


def write_extractive(
    profile: CareerProfile,
    plan: ResumePlan,
    reqs: list[Requirement],
    evidence: dict[str, list[EvidenceHit]],
) -> ResumeDraft:
    idx = EvidenceIndex(profile)
    draft = _skeleton(profile, plan)
    draft.summary = _extractive_summary(profile, reqs, evidence)
    for sec in plan.sections:
        out = ResumeSection(name=sec.name)
        for pe in sec.entries:
            item = idx.items.get(pe.item_id)
            if item is None:
                continue
            bullets = [
                Bullet(
                    id=f"{pe.item_id}#{n}",
                    text=idx.items[b].text,
                    evidence_ids=[b],
                    requirements_covered=_covered(idx.items[b].text, reqs),
                )
                for n, b in enumerate(pe.bullet_ids)
                if b in idx.items
            ]
            details = item.data.get("details")
            if not bullets and isinstance(details, list):
                bullets = [
                    Bullet(id=f"{pe.item_id}#d{n}", text=str(d), evidence_ids=[item.id])
                    for n, d in enumerate(details[:2])
                ]
            out.entries.append(
                ResumeEntry(
                    item_id=item.id, title=item.text, dates=format_dates(item), bullets=bullets
                )
            )
        if out.entries:
            draft.sections.append(out)
    return draft


async def write_with_llm(
    llm,
    profile: CareerProfile,
    plan: ResumePlan,
    reqs: list[Requirement],
    job_title: str,
    instructions: list[str],
    feedback: list[str],
) -> ResumeDraft:
    idx = EvidenceIndex(profile)
    entries_in = []
    for sec in plan.sections:
        for pe in sec.entries:
            item = idx.items.get(pe.item_id)
            if item is None or sec.name not in ("Experience", "Projects"):
                continue
            entries_in.append(
                {
                    "item_id": item.id,
                    "title": item.text,
                    "budget": pe.bullet_budget,
                    "evidence": [{"id": item.id, "text": idx.text(item.id)}]
                    + [
                        {"id": b, "text": idx.items[b].text}
                        for b in pe.bullet_ids
                        if b in idx.items
                    ],
                }
            )
    prompt = PROMPT.format(
        job_title=job_title,
        requirements=", ".join(f"{r.id}: {r.name}" for r in reqs),
        instructions="; ".join(instructions) or "none",
        feedback="; ".join(feedback) or "none",
        entries=json.dumps(entries_in, ensure_ascii=False),
    )
    out = await llm.with_structured_output(_LLMResume).ainvoke(prompt)
    assert isinstance(out, _LLMResume)
    by_item = {e.item_id: e for e in out.entries}

    draft = _skeleton(profile, plan)
    if out.summary:
        draft.summary = Bullet(id="summary", origin="ai", **out.summary.model_dump())
    for sec in plan.sections:
        res = ResumeSection(name=sec.name)
        for pe in sec.entries:
            item = idx.items.get(pe.item_id)
            if item is None:
                continue
            written = by_item.get(item.id)
            if written:
                bullets = [
                    Bullet(id=f"{item.id}#{n}", origin="ai", **b.model_dump())
                    for n, b in enumerate(written.bullets[: max(pe.bullet_budget, 1)])
                ]
            else:  # education, certifications, ... are copied, never rewritten
                bullets = [
                    Bullet(id=f"{item.id}#{n}", text=idx.items[b].text, evidence_ids=[b])
                    for n, b in enumerate(pe.bullet_ids)
                    if b in idx.items
                ]
            res.entries.append(
                ResumeEntry(
                    item_id=item.id, title=item.text, dates=format_dates(item), bullets=bullets
                )
            )
        if res.entries:
            draft.sections.append(res)
    return draft


def feedback_from(state: TailoringState) -> list[str]:
    fb: list[str] = []
    if state.get("validation"):
        for c in ValidationReport.model_validate(state["validation"]).unsupported:
            fb.append(
                f"Bullet {c.bullet_id} is NOT supported by its evidence ({c.reason}). "
                "Rewrite it strictly from the evidence or drop it."
            )
    if state.get("critique"):
        fb += [
            f"{n.bullet_id}: {n.suggestion}"
            for n in Critique.model_validate(state["critique"]).notes[:8]
        ]
    if state.get("ats"):
        fb += ATSReport.model_validate(state["ats"]).fixes[:5]
    return fb


async def resume_writer(state: TailoringState) -> TailoringState:
    profile = CareerProfile.model_validate(state["profile"])
    plan = ResumePlan.model_validate(state["plan"])
    reqs = [Requirement.model_validate(r) for r in state["requirements"]]
    evidence = {k: [EvidenceHit.model_validate(h) for h in v] for k, v in state["evidence"].items()}
    instructions = state.get("user_instructions", [])

    llm = get_llm("write")
    method = "extractive"
    draft = None
    if llm is not None:
        try:
            jd = JDResult.model_validate(state["jd"])
            draft = await write_with_llm(
                llm, profile, plan, reqs, jd.analysis.title, instructions, feedback_from(state)
            )
            method = "llm"
        except Exception as exc:
            # A failed *revision* (e.g. a rate limit on round 2) keeps the AI draft from the
            # previous round of this plan instead of regressing to plain extractive bullets.
            # The fact validator already checked that draft, and review strips anything
            # unsupported. After the user asks for changes, round resets to 0 and the plan
            # may differ, so the old draft no longer fits: fall back to extractive then.
            if (
                state.get("round", 0) > 0
                and state.get("writer_method") == "llm"
                and state.get("draft")
            ):
                log_failure(log, "LLM writer revision (keeping the previous AI draft)", exc)
                return {"round": state.get("round", 0) + 1, "writer_stalled": True}
            log_failure(log, "LLM writer (falling back to extractive)", exc)
    if draft is None:
        draft = write_extractive(profile, plan, reqs, evidence)
    return {
        "draft": draft.model_dump(mode="json"),
        "writer_method": method,
        "round": state.get("round", 0) + 1,
        "writer_stalled": False,
    }
