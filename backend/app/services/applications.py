"""Applications + the Phase 2 analysis pipeline:

    jd_analyzer -> requirement_extractor -> evidence_retriever -> gap_analyzer

Phase 3 moves these steps into the LangGraph graph; the functions stay the same.
"""

import hashlib
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.db.tables import ApplicationRow
from app.jd.analyzer import analyze_jd
from app.jd.mentions import find_mentions
from app.models.applications import (
    Application,
    ApplicationCreate,
    ApplicationSummary,
    ApplicationUpdate,
)
from app.models.gaps import AnalysisReport
from app.models.jd import JDResult
from app.rag.gaps import analyze_gaps
from app.rag.indexer import embed_missing
from app.rag.retriever import retrieve
from app.repositories.applications import ApplicationRepository


def jd_hash(text: str) -> str:
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def _summary(row: ApplicationRow) -> ApplicationSummary:
    s = ApplicationSummary.model_validate(row)
    if row.analysis:
        s.fit_percent = row.analysis.get("gaps", {}).get("fit_percent")
    return s


def _full(row: ApplicationRow) -> Application:
    analysis = AnalysisReport.model_validate(row.analysis) if row.analysis else None
    return Application(
        **_summary(row).model_dump(),
        jd_text=row.jd_text,
        notes=row.notes,
        analysis=analysis,
        jd_mentions=find_mentions(row.jd_text, analysis.jd.requirements) if analysis else [],
    )


class ApplicationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = ApplicationRepository(session)

    async def create(self, user_id: uuid.UUID, body: ApplicationCreate) -> Application:
        row = ApplicationRow(
            user_id=user_id,
            company=body.company,
            role=body.role,
            jd_text=body.jd_text.strip(),
            jd_hash=jd_hash(body.jd_text),
            status="draft",
        )
        row = await self.repo.add(row)
        await self.session.commit()
        return _full(row)

    async def list(self, user_id: uuid.UUID) -> list[ApplicationSummary]:
        return [_summary(r) for r in await self.repo.list(user_id)]

    async def get(self, user_id: uuid.UUID, app_id: uuid.UUID) -> Application:
        return _full(await self._row(user_id, app_id))

    async def update(
        self, user_id: uuid.UUID, app_id: uuid.UUID, body: ApplicationUpdate
    ) -> Application:
        row = await self._row(user_id, app_id)
        for field, value in body.model_dump(exclude_unset=True).items():
            if field == "status" and value is None:
                continue
            setattr(row, field, value)
        row = await self.repo.save(row)
        await self.session.commit()
        return _full(row)

    async def delete(self, user_id: uuid.UUID, app_id: uuid.UUID) -> None:
        if not await self.repo.delete(user_id, app_id):
            raise NotFoundError("Application not found")
        await self.session.commit()

    async def analyze(self, user_id: uuid.UUID, app_id: uuid.UUID) -> Application:
        """Run JD analysis + retrieval + gap analysis and store the report."""
        row = await self._row(user_id, app_id)

        cached = await self.repo.cached_analysis(row.jd_hash)
        if cached:
            jd = JDResult.model_validate(cached)
        else:
            jd = await analyze_jd(row.jd_text)
            if jd.method == "llm":
                await self.repo.cache_analysis(row.jd_hash, jd.model_dump(mode="json"))

        # Items saved while embeddings were unavailable get a second chance here.
        await embed_missing(self.session, user_id)
        evidence, unembedded = await retrieve(self.session, user_id, jd.requirements)
        gaps = analyze_gaps(jd.requirements, evidence, unembedded)

        row.analysis = AnalysisReport(jd=jd, gaps=gaps).model_dump(mode="json")
        row.analyzed_at = datetime.now(UTC)
        row.role = row.role or jd.analysis.title
        row.company = row.company or jd.analysis.company
        row = await self.repo.save(row)
        await self.session.commit()
        return _full(row)

    async def _row(self, user_id: uuid.UUID, app_id: uuid.UUID) -> ApplicationRow:
        row = await self.repo.get(user_id, app_id)
        if row is None:
            raise NotFoundError("Application not found")
        return row
