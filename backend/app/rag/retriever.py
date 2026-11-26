"""Node 3 (evidence_retriever): find and rank profile evidence for each requirement.

Per requirement:
  1. vector search (pgvector cosine) over this user's items, top-k
  2. keyword boost: +0.15 and at least MATCH_FLOOR when the item names the skill
  3. small recency boost for recent / current items
No LLM involved (docs/components/evidence-retrieval.md).
"""

import asyncio
import uuid
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.tables import ProfileItemRow
from app.jd import taxonomy
from app.models.gaps import EvidenceHit
from app.models.jd import Requirement
from app.rag.chunking import chunk_text
from app.rag.embeddings import get_embedder

TOP_K = 8
KEEP = 3  # hits kept per requirement
KEYWORD_BOOST = 0.15
KEYWORD_FLOOR = 0.62  # an explicit mention is at least a match
RECENCY_BOOST = 0.03
MIN_SCORE = 0.25
SKILL_CATEGORIES = ("technical_skill", "tool", "soft_skill")


@dataclass
class Candidate:
    item: ProfileItemRow
    parent: ProfileItemRow | None
    similarity: float  # cosine, -1..1; 0 when the item has no embedding


def query_text(req: Requirement) -> str:
    terms = [req.name, *req.aliases]
    if req.category in SKILL_CATEGORIES:
        terms += [a for a in taxonomy.aliases_of(req.name) if len(a) > 3][:3]
        return f"Experience using {', '.join(dict.fromkeys(terms))}"
    return req.name


def _is_recent(item: ProfileItemRow, parent: ProfileItemRow | None, today: date) -> bool:
    src = parent or item
    if (src.data or {}).get("current"):
        return True
    end = src.end_date or src.start_date
    return bool(end) and int(end[:4]) >= today.year - 2


def rank(
    req: Requirement, candidates: list[Candidate], today: date | None = None
) -> list[EvidenceHit]:
    """Score candidates for one requirement. Pure function, unit-tested."""
    today = today or date.today()
    hits: list[EvidenceHit] = []
    for c in candidates:
        score = max(c.similarity, 0.0)
        keyword = False
        if req.category in SKILL_CATEGORIES:
            haystack = " ".join([c.item.text, *c.item.skills])
            keyword = any(taxonomy.mentions(haystack, n) for n in [req.name, *req.aliases])
            if keyword:
                score = max(score + KEYWORD_BOOST, KEYWORD_FLOOR)
        if score > 0 and _is_recent(c.item, c.parent, today):
            score += RECENCY_BOOST
        score = min(round(score, 3), 1.0)
        if score >= MIN_SCORE:
            hits.append(
                EvidenceHit(
                    evidence_id=c.item.id,
                    score=score,
                    snippet=chunk_text(c.item, c.parent)[:240],
                    item_type=c.item.type,
                    keyword_match=keyword,
                )
            )
    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:KEEP]


async def retrieve(
    session: AsyncSession, user_id: uuid.UUID, requirements: list[Requirement]
) -> tuple[dict[str, list[EvidenceHit]], int]:
    """Return ({requirement_id: hits}, number of items without an embedding)."""
    items = list(
        (
            await session.execute(select(ProfileItemRow).where(ProfileItemRow.user_id == user_id))
        ).scalars()
    )
    if not items or not requirements:
        return {r.id: [] for r in requirements}, 0
    by_id = {i.id: i for i in items}
    unembedded = sum(1 for i in items if i.embedding is None)

    query_vecs = await asyncio.to_thread(
        get_embedder().embed, [query_text(r) for r in requirements]
    )

    out: dict[str, list[EvidenceHit]] = {}
    for req, qvec in zip(requirements, query_vecs, strict=True):
        distance = ProfileItemRow.embedding.cosine_distance(qvec)
        rows = await session.execute(
            select(ProfileItemRow.id, (1 - distance).label("sim"))
            .where(ProfileItemRow.user_id == user_id, ProfileItemRow.embedding.is_not(None))
            .order_by(distance)
            .limit(TOP_K)
        )
        sims = {row.id: float(row.sim) for row in rows}
        # Candidates = vector top-k  ∪  every item that names the skill (cheap: profiles are small).
        pool = set(sims)
        if req.category in SKILL_CATEGORIES:
            names = [req.name, *req.aliases]
            pool |= {
                i.id
                for i in items
                if any(taxonomy.mentions(" ".join([i.text, *i.skills]), n) for n in names)
            }
        candidates = [
            Candidate(by_id[i], by_id.get(by_id[i].parent_id or ""), sims.get(i, 0.0)) for i in pool
        ]
        out[req.id] = rank(req, candidates)
    return out, unembedded
