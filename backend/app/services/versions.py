"""Resume versions (Feature G, docs/components/version-management.md).

- An approved run becomes a version automatically.
- Editing a version creates a NEW revision; exported revisions are immutable.
- Export renders PDF + DOCX, runs the parseability check and completes the ATS score.
- Versions never modify the master profile.
"""

import hashlib
import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import undefer

from app.agents.nodes.ats_scorer import score as ats_score
from app.agents.nodes.ats_scorer import with_check
from app.agents.nodes.fact_validator import validate_draft
from app.core.errors import ConflictError, NotFoundError, ValidationFailed
from app.db.tables import ApplicationRow, ResumeVersionRow
from app.models.gaps import GapReport
from app.models.jd import JDResult
from app.models.profile import CareerProfile
from app.models.resume import ATSReport, ResumeDraft, ValidationReport
from app.models.versions import (
    BulletDiff,
    EditRequest,
    Version,
    VersionDiff,
    VersionSummary,
)
from app.render import parseability
from app.render.docx import render_docx
from app.render.pdf import render_pdf
from app.services.profile import ProfileService


def profile_hash(profile: CareerProfile | dict[str, Any]) -> str:
    p = profile if isinstance(profile, CareerProfile) else CareerProfile.model_validate(profile)
    rows = sorted(f"{i.id}|{i.text}|{i.start_date}|{i.end_date}" for i in p.items)
    return hashlib.sha256("\n".join(rows).encode()).hexdigest()


def diff_drafts(a: ResumeDraft, b: ResumeDraft) -> list[BulletDiff]:
    before = {x.id: x.text for x in a.bullets()}
    after = {x.id: x.text for x in b.bullets()}
    out = [
        BulletDiff(bullet_id=i, change="removed", before=t)
        for i, t in before.items()
        if i not in after
    ]
    out += [
        BulletDiff(bullet_id=i, change="added", after=t)
        for i, t in after.items()
        if i not in before
    ]
    out += [
        BulletDiff(bullet_id=i, change="changed", before=before[i], after=t)
        for i, t in after.items()
        if i in before and before[i] != t
    ]
    return out


def apply_edits(draft: ResumeDraft, req: EditRequest) -> ResumeDraft:
    draft = draft.model_copy(deep=True)
    edits = {e.bullet_id: e for e in req.edits}
    found = set()
    if draft.summary and draft.summary.id in edits:
        e = edits[draft.summary.id]
        found.add(e.bullet_id)
        if e.delete:
            draft.summary = None
        else:
            draft.summary.text, draft.summary.origin = (e.text or "").strip(), "user_edit"
    for s in draft.sections:
        for entry in s.entries:
            keep = []
            for b in entry.bullets:
                e = edits.get(b.id)
                if e is None:
                    keep.append(b)
                    continue
                found.add(b.id)
                if not e.delete:
                    if not (e.text or "").strip():
                        raise ValidationFailed(f"Bullet {b.id}: text can't be empty")
                    b.text, b.origin = e.text.strip(), "user_edit"
                    keep.append(b)
            entry.bullets = keep
    unknown = set(edits) - found
    if unknown:
        raise ValidationFailed(f"Unknown bullet id(s): {', '.join(sorted(unknown))}")
    return draft


class VersionService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- create -----------------------------------------------------------------

    async def create_from_run(
        self,
        user_id: uuid.UUID,
        application_id: uuid.UUID,
        run_id: uuid.UUID,
        state: dict[str, Any],
    ) -> ResumeVersionRow:
        existing = (
            await self.session.execute(
                select(ResumeVersionRow).where(ResumeVersionRow.run_id == run_id)
            )
        ).scalar_one_or_none()
        if existing:
            return existing
        row = ResumeVersionRow(
            user_id=user_id,
            application_id=application_id,
            run_id=run_id,
            revision=await self._next_revision(application_id),
            origin="approved_run",
            draft=state["draft"],
            validation=state.get("validation"),
            ats=state.get("ats"),
            profile_hash=profile_hash(state["profile"]),
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def edit(self, user_id: uuid.UUID, version_id: uuid.UUID, req: EditRequest) -> Version:
        base = await self._row(user_id, version_id)
        draft = apply_edits(ResumeDraft.model_validate(base.draft), req)
        profile = await ProfileService(self.session).get_profile(user_id)
        # Re-check claims: user edits are flagged (not removed). You are the authority on
        # your own facts, but unsupported lines are shown so you can add them to your profile.
        validation = await validate_draft(draft, profile, use_llm=False)
        ats = await self._rescore(base.application_id, draft)

        if ats is None and base.ats:
            ats = ATSReport.model_validate(base.ats)
        row = ResumeVersionRow(
            user_id=user_id,
            application_id=base.application_id,
            run_id=base.run_id,
            parent_version_id=base.id,
            revision=await self._next_revision(base.application_id),
            origin="user_edit",
            draft=draft.model_dump(mode="json"),
            validation=validation.model_dump(mode="json"),
            ats=ats.model_dump(mode="json") if ats else None,
            profile_hash=profile_hash(profile),
        )
        self.session.add(row)
        await self.session.commit()
        await self.session.refresh(row)
        return await self._view(row)

    # --- export -----------------------------------------------------------------

    async def export(self, user_id: uuid.UUID, version_id: uuid.UUID) -> Version:
        row = await self._row(user_id, version_id, with_files=True)
        if row.exported_at:
            return await self._view(row)  # immutable once exported
        draft = ResumeDraft.model_validate(row.draft)
        validation = ValidationReport.model_validate(row.validation or {"checks": []})
        by_id = {b.id: b for b in draft.bullets()}
        ai_unsupported = [
            c.bullet_id
            for c in validation.unsupported
            if by_id.get(c.bullet_id) and by_id[c.bullet_id].origin != "user_edit"
        ]
        if ai_unsupported:
            raise ConflictError(
                "Unsupported AI-written bullets can't be exported (ADR 0004)",
                {"bullet_ids": ai_unsupported},
            )
        pdf = render_pdf(draft)
        row.pdf, row.docx = pdf, render_docx(draft)
        if row.ats:
            row.ats = with_check(
                ATSReport.model_validate(row.ats), parseability.check(draft, pdf)
            ).model_dump(mode="json")
        row.exported_at = datetime.now(UTC)
        await self.session.commit()
        await self.session.refresh(row)
        return await self._view(row)

    async def file(self, user_id: uuid.UUID, version_id: uuid.UUID, fmt: str) -> tuple[bytes, str]:
        row = await self._row(user_id, version_id, with_files=True)
        data = row.pdf if fmt == "pdf" else row.docx if fmt == "docx" else None
        if data is None:
            raise NotFoundError(
                "Export this version first"
                if fmt in ("pdf", "docx")
                else "Format must be pdf or docx"
            )
        draft = ResumeDraft.model_validate(row.draft)
        app = await self.session.get(ApplicationRow, row.application_id)
        parts = [draft.name or "Resume", app.company if app else None, f"v{row.revision}"]
        name = "_".join(p.replace(" ", "-") for p in parts if p)
        return data, f"{name}.{fmt}"

    # --- reads --------------------------------------------------------------------

    async def list(self, user_id: uuid.UUID, application_id: uuid.UUID) -> list[VersionSummary]:
        rows = await self.session.execute(
            select(ResumeVersionRow)
            .where(
                ResumeVersionRow.user_id == user_id,
                ResumeVersionRow.application_id == application_id,
            )
            .order_by(ResumeVersionRow.revision.desc())
        )
        return [self._summary(r) for r in rows.scalars()]

    async def get(self, user_id: uuid.UUID, version_id: uuid.UUID) -> Version:
        return await self._view(await self._row(user_id, version_id))

    async def diff(
        self, user_id: uuid.UUID, version_id: uuid.UUID, against: uuid.UUID
    ) -> VersionDiff:
        a = await self._row(user_id, against)
        b = await self._row(user_id, version_id)
        return VersionDiff(
            from_revision=a.revision,
            to_revision=b.revision,
            bullets=diff_drafts(
                ResumeDraft.model_validate(a.draft), ResumeDraft.model_validate(b.draft)
            ),
        )

    # --- helpers --------------------------------------------------------------------

    async def _rescore(self, application_id: uuid.UUID, draft: ResumeDraft) -> ATSReport | None:
        app = await self.session.get(ApplicationRow, application_id)
        analysis = (app.analysis or {}) if app else {}
        if not analysis.get("jd"):
            return None
        jd = JDResult.model_validate(analysis["jd"])
        gaps = GapReport.model_validate(analysis["gaps"]) if analysis.get("gaps") else None
        return await ats_score(draft, jd, jd.requirements, gaps, target_words=600)

    async def _next_revision(self, application_id: uuid.UUID) -> int:
        current = await self.session.scalar(
            select(func.max(ResumeVersionRow.revision)).where(
                ResumeVersionRow.application_id == application_id
            )
        )
        return (current or 0) + 1

    async def _row(
        self, user_id: uuid.UUID, version_id: uuid.UUID, with_files: bool = False
    ) -> ResumeVersionRow:
        q = select(ResumeVersionRow).where(
            ResumeVersionRow.id == version_id, ResumeVersionRow.user_id == user_id
        )
        if with_files:
            q = q.options(undefer(ResumeVersionRow.pdf), undefer(ResumeVersionRow.docx))
        row = (await self.session.execute(q)).scalar_one_or_none()
        if row is None:
            raise NotFoundError("Version not found")
        return row

    @staticmethod
    def _summary(row: ResumeVersionRow) -> VersionSummary:
        s = VersionSummary.model_validate(row)
        s.ats_total = (row.ats or {}).get("total")
        return s

    async def _view(self, row: ResumeVersionRow) -> Version:
        current = await ProfileService(self.session).get_profile(row.user_id)
        return Version(
            **self._summary(row).model_dump(),
            draft=row.draft,
            validation=row.validation,
            ats=row.ats,
            profile_changed_since=profile_hash(current) != row.profile_hash,
        )
