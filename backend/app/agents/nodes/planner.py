"""Node 6: resume_planner — decide WHAT goes in before anything is written.

Deterministic: every included entry is chosen by its retrieved evidence
scores, so the plan is explainable ("Study Buddy covers python, rag, langchain").
"""

from collections import defaultdict

from app.agents.state import TailoringState
from app.models.gaps import EvidenceHit
from app.models.jd import JDResult, Requirement
from app.models.profile import CareerProfile, ProfileItem
from app.models.resume import PlannedEntry, PlannedSection, ResumePlan

MAX_PROJECTS = 4
MAX_LIST_ITEMS = 3
MAX_SKILLS = 15


def _one_page(instructions: list[str]) -> bool:
    return any("one page" in i.lower() or "1 page" in i.lower() for i in instructions)


def build_plan(
    profile: CareerProfile,
    requirements: list[Requirement],
    evidence: dict[str, list[EvidenceHit]],
    seniority: str,
    instructions: list[str],
) -> ResumePlan:
    items = {i.id: i for i in profile.items}
    credit: dict[str, float] = defaultdict(float)  # top-level item -> weighted evidence
    covers: dict[str, set[str]] = defaultdict(set)
    hit_bullets: dict[str, dict[str, float]] = defaultdict(dict)  # parent -> {bullet: score}
    skill_score: dict[str, float] = defaultdict(float)

    for req in requirements:
        for hit in evidence.get(req.id, []):
            item = items.get(hit.evidence_id)
            if item is None:
                continue
            top = items.get(item.parent_id) if item.parent_id else item
            if top is None:
                continue
            credit[top.id] += hit.score * req.weight
            covers[top.id].add(req.id)
            if item.parent_id:
                prev = hit_bullets[top.id].get(item.id, 0.0)
                hit_bullets[top.id][item.id] = max(prev, hit.score)
            if item.type == "skill":
                skill_score[item.id] += hit.score * req.weight

    compact = _one_page(instructions)
    bullets_of: dict[str, list[ProfileItem]] = defaultdict(list)
    for i in sorted(profile.items, key=lambda i: i.position):
        if i.parent_id:
            bullets_of[i.parent_id].append(i)

    def entry(item: ProfileItem, rank: int) -> PlannedEntry:
        budget = (4 if rank == 0 else 3) if credit[item.id] > 0 else 2
        if compact:
            budget = min(budget, 3 if rank == 0 else 2)
        relevant = sorted(hit_bullets[item.id], key=hit_bullets[item.id].get, reverse=True)
        rest = [b.id for b in bullets_of[item.id] if b.id not in relevant]
        return PlannedEntry(
            item_id=item.id,
            bullet_ids=(relevant + rest)[:budget],
            bullet_budget=budget,
            covers=sorted(covers[item.id]),
        )

    def ranked(item_type: str) -> list[ProfileItem]:
        of_type = [i for i in profile.items if i.type == item_type]
        # most evidence first; ties broken by recency
        return sorted(
            of_type,
            key=lambda i: (credit[i.id], i.end_date or "9999", i.start_date or ""),
            reverse=True,
        )

    experience = ranked("experience")
    projects = [p for p in ranked("project") if credit[p.id] > 0][: 3 if compact else MAX_PROJECTS]
    if not projects:
        projects = ranked("project")[:2]
    education = ranked("education")

    sections: list[PlannedSection] = []
    exp_sec = PlannedSection(
        name="Experience", entries=[entry(e, n) for n, e in enumerate(experience)]
    )
    proj_sec = PlannedSection(
        name="Projects", entries=[entry(p, n) for n, p in enumerate(projects)]
    )
    edu_sec = PlannedSection(
        name="Education", entries=[PlannedEntry(item_id=e.id) for e in education]
    )

    exp_credit = sum(credit[e.id] for e in experience)
    proj_credit = sum(credit[p.id] for p in projects)
    if seniority in ("intern", "entry", "unknown"):
        order = (
            [edu_sec, proj_sec, exp_sec]
            if proj_credit >= exp_credit
            else [edu_sec, exp_sec, proj_sec]
        )
    else:
        order = [exp_sec, proj_sec, edu_sec]
    sections += [s for s in order if s.entries]

    for item_type, name in (
        ("certification", "Certifications"),
        ("achievement", "Achievements"),
        ("hackathon", "Hackathons"),
    ):
        chosen = ranked(item_type)[: 2 if compact else MAX_LIST_ITEMS]
        if chosen:
            sections.append(
                PlannedSection(name=name, entries=[PlannedEntry(item_id=i.id) for i in chosen])
            )

    skills = [i for i in profile.items if i.type == "skill"]
    skills.sort(key=lambda s: skill_score[s.id], reverse=True)
    notes = [
        f"{items[e.item_id].text}: covers {len(e.covers)} requirement(s)"
        for s in sections
        for e in s.entries
        if e.covers
    ]
    return ResumePlan(
        sections=sections,
        skill_ids=[s.id for s in skills[:MAX_SKILLS]],
        target_words=450 if compact else 600,
        notes=notes,
    )


async def resume_planner(state: TailoringState) -> TailoringState:
    jd = JDResult.model_validate(state["jd"])
    plan = build_plan(
        CareerProfile.model_validate(state["profile"]),
        [Requirement.model_validate(r) for r in state["requirements"]],
        {k: [EvidenceHit.model_validate(h) for h in v] for k, v in state["evidence"].items()},
        jd.analysis.seniority,
        state.get("user_instructions", []),
    )
    return {"plan": plan.model_dump(mode="json")}
