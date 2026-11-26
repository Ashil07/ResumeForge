"""Generation runs: start / resume the LangGraph workflow and stream its progress.

Streaming format: Server-Sent Events.
  event: node        data: {"node": "resume_writer", "summary": "..."}
  event: needs_input data: {"type": "gap_questions" | "review", ...}
  event: state       data: RunView   (always last)
  event: error       data: {"message": "..."}
"""

import json
import logging
import uuid
from collections.abc import AsyncIterator
from typing import Any

from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.deps import Deps
from app.agents.graph import initial_state
from app.core.errors import ConflictError, NotFoundError, ValidationFailed
from app.db.tables import ApplicationRow, GenerationRunRow
from app.models.profile import BULLET_PARENT, ProfileItemCreate
from app.models.runs import GapAnswer, GenerateRequest, ResumeRequest, RunSummary, RunView
from app.services.profile import ProfileService
from app.services.versions import VersionService

log = logging.getLogger(__name__)

NODE_LABELS = {
    "jd_analyzer": "Analysed the job description",
    "requirement_extractor": "Built the requirement checklist",
    "evidence_retriever": "Searched your profile for evidence",
    "gap_analyzer": "Compared requirements with your evidence",
    "ask_user_gaps": "Recorded your answers",
    "resume_planner": "Planned what to include",
    "resume_writer": "Wrote the tailored resume",
    "critic": "Reviewed bullet quality",
    "fact_validator": "Checked every claim against your profile",
    "ats_scorer": "Estimated ATS compatibility",
    "human_review": "Applied your review",
}


def sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, default=str)}\n\n"


def _summary(node: str, update: dict | None) -> str:
    update = update or {}
    label = NODE_LABELS.get(node, node)
    if node == "gap_analyzer" and "gaps" in update:
        g = update["gaps"]
        return f"{label}: {g['matched']} matched, {g['partial']} partial, {g['missing']} missing"
    if node == "fact_validator" and "validation" in update:
        bad = sum(c["verdict"] == "unsupported" for c in update["validation"]["checks"])
        return f"{label}: {bad} unsupported" if bad else f"{label}: all supported"
    if node == "ats_scorer" and "ats" in update:
        return f"{label}: {update['ats']['total']}/100"
    if node == "resume_writer" and "writer_method" in update:
        how = "AI rewrite" if update["writer_method"] == "llm" else "your own bullets"
        return f"{label} (round {update.get('round')}, {how})"
    return label


def _pending(snapshot) -> dict | None:
    interrupts = getattr(snapshot, "interrupts", None)
    if interrupts is None:
        interrupts = tuple(i for t in snapshot.tasks for i in t.interrupts)
    return interrupts[0].value if interrupts else None


def _status(snapshot) -> str:
    pending = _pending(snapshot)
    if pending:
        return "needs_gap_answers" if pending.get("type") == "gap_questions" else "in_review"
    if not snapshot.next and snapshot.values.get("status") == "approved":
        return "approved"
    return "running" if snapshot.next else snapshot.values.get("status", "running")


class RunService:
    def __init__(
        self,
        session: AsyncSession,
        sessionmaker: async_sessionmaker[AsyncSession],
        graph: CompiledStateGraph,
    ):
        self.session = session
        self.sessionmaker = sessionmaker
        self.graph = graph

    # --- setup (inside the request) ---------------------------------------------

    async def start(
        self, user_id: uuid.UUID, app_id: uuid.UUID, body: GenerateRequest
    ) -> tuple[GenerationRunRow, dict]:
        app = (
            await self.session.execute(
                select(ApplicationRow).where(
                    ApplicationRow.id == app_id, ApplicationRow.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if app is None:
            raise NotFoundError("Application not found")
        run = GenerationRunRow(user_id=user_id, application_id=app_id, status="running")
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)
        jd = (app.analysis or {}).get("jd")  # reuse the Job Analysis result if present
        state = initial_state(
            str(user_id),
            str(app_id),
            app.jd_text,
            jd,
            body.instructions,
            body.max_rounds,
            body.target_score,
        )
        return run, state

    async def prepare_resume(
        self, user_id: uuid.UUID, run_id: uuid.UUID, body: ResumeRequest
    ) -> tuple[GenerationRunRow, Command]:
        run = await self._run(user_id, run_id)
        snapshot = await self.graph.aget_state(self._config(run))
        pending = _pending(snapshot)
        if not pending:
            raise ConflictError("This run isn't waiting for input")
        if pending["type"] == "gap_questions":
            if body.gap_answers is None:
                raise ValidationFailed("This run is waiting for gap_answers")
            await self._save_gap_answers(user_id, body.gap_answers)
            return run, Command(resume=[a.model_dump() for a in body.gap_answers])
        if body.review is None:
            raise ValidationFailed("This run is waiting for a review decision")
        return run, Command(resume=body.review.model_dump())

    async def _save_gap_answers(self, user_id: uuid.UUID, answers: list[GapAnswer]) -> None:
        """The USER confirms these facts; we save them as their profile items."""
        profile = ProfileService(self.session)
        for a in answers:
            if not a.has_experience or not (a.details or "").strip():
                continue
            details = a.details.strip()
            if a.parent_id:
                parent = await profile.repo.get_item(user_id, a.parent_id)
                if parent is None or parent.type not in BULLET_PARENT.values():
                    raise ValidationFailed("parent_id must be one of your projects or experience")
                bullet_type = next(b for b, p in BULLET_PARENT.items() if p == parent.type)
                body = ProfileItemCreate(
                    type=bullet_type, parent_id=parent.id, text=details, skills=[a.name]
                )
            else:
                body = ProfileItemCreate(
                    type="skill", text=a.name, skills=[a.name], data={"details": [details]}
                )
            await profile.add_item(user_id, body, source="gap_answer")

    # --- streaming (outlives the request: uses its own sessions) ------------------

    async def stream(
        self, user_id: uuid.UUID, run: GenerationRunRow, graph_input: Any
    ) -> AsyncIterator[str]:
        config = self._config(run, Deps(sessionmaker=self.sessionmaker, user_id=user_id))
        try:
            async for chunk in self.graph.astream(graph_input, config, stream_mode="updates"):
                for node, update in chunk.items():
                    if node == "__interrupt__":
                        yield sse("needs_input", update[0].value)
                    else:
                        yield sse("node", {"node": node, "summary": _summary(node, update)})
            status = None
        except Exception as exc:
            log.exception("Run %s failed", run.id)
            status = "failed"
            yield sse("error", {"message": f"The run failed: {type(exc).__name__}"})
        view = await self._finish(run.id, config, status)
        yield sse("state", view.model_dump(mode="json"))

    async def _finish(self, run_id: uuid.UUID, config: dict, forced_status: str | None) -> RunView:
        snapshot = await self.graph.aget_state(config)
        async with self.sessionmaker() as s:
            run = await s.get(GenerationRunRow, run_id)
            assert run is not None
            run.status = forced_status or _status(snapshot)
            run.ats_total = (snapshot.values.get("ats") or {}).get("total")
            if run.status == "approved":
                # Approval saves the resume as a new version of this application.
                await VersionService(s).create_from_run(
                    run.user_id, run.application_id, run.id, snapshot.values
                )
            await s.commit()
            await s.refresh(run)
        return self._view(run, snapshot)

    # --- reads --------------------------------------------------------------------

    async def get(self, user_id: uuid.UUID, run_id: uuid.UUID) -> RunView:
        run = await self._run(user_id, run_id)
        return self._view(run, await self.graph.aget_state(self._config(run)))

    async def list_for_application(self, user_id: uuid.UUID, app_id: uuid.UUID) -> list[RunSummary]:
        rows = await self.session.execute(
            select(GenerationRunRow)
            .where(GenerationRunRow.user_id == user_id, GenerationRunRow.application_id == app_id)
            .order_by(GenerationRunRow.created_at.desc())
        )
        return [RunSummary.model_validate(r) for r in rows.scalars()]

    def _view(self, run: GenerationRunRow, snapshot) -> RunView:
        v = snapshot.values or {}
        return RunView(
            **RunSummary.model_validate(run).model_dump(),
            pending=_pending(snapshot),
            round=v.get("round", 0),
            writer_method=v.get("writer_method"),
            instructions=v.get("user_instructions", []),
            gaps=v.get("gaps"),
            plan_notes=(v.get("plan") or {}).get("notes", []),
            draft=v.get("draft"),
            validation=v.get("validation"),
            critique=v.get("critique"),
            ats=v.get("ats"),
            removed_bullets=v.get("removed_bullets", []),
        )

    async def _run(self, user_id: uuid.UUID, run_id: uuid.UUID) -> GenerationRunRow:
        run = (
            await self.session.execute(
                select(GenerationRunRow).where(
                    GenerationRunRow.id == run_id, GenerationRunRow.user_id == user_id
                )
            )
        ).scalar_one_or_none()
        if run is None:
            raise NotFoundError("Run not found")
        return run

    @staticmethod
    def _config(run: GenerationRunRow, deps: Deps | None = None) -> dict:
        configurable: dict[str, Any] = {"thread_id": str(run.id)}
        if deps is not None:
            configurable["deps"] = deps
        return {"configurable": configurable}
