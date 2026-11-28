"""Career profile use cases (Feature A).

Only user actions reach this service. Agents never write to the profile
(ADR 0004); gap answers arrive here only after the user confirms them.
"""

import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError, ValidationFailed
from app.db.tables import ProfileItemRow
from app.models.profile import (
    BULLET_PARENT,
    CareerProfile,
    PersonalInfo,
    ProfileCompletion,
    ProfileDraft,
    ProfileItem,
    ProfileItemCreate,
    ProfileItemUpdate,
    Source,
)
from app.rag.indexer import embed_items
from app.repositories.profile import ProfileRepository
from app.services.evidence_ids import new_evidence_id

# Weighted sections for the Dashboard's completion ring (sum = 100).
COMPLETION_WEIGHTS: dict[str, int] = {
    "personal": 15,
    "education": 15,
    "skill": 15,
    "project": 20,
    "experience": 15,
    "certification": 5,
    "achievement": 5,
    "hackathon": 5,
    "link": 5,
}


class ProfileService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = ProfileRepository(session)

    # --- read ---------------------------------------------------------

    async def get_profile(self, user_id: uuid.UUID) -> CareerProfile:
        personal = PersonalInfo.model_validate(await self.repo.get_personal(user_id))
        items = [ProfileItem.model_validate(r) for r in await self.repo.list_items(user_id)]
        return CareerProfile(personal=personal, items=items)

    async def completion(self, user_id: uuid.UUID) -> ProfileCompletion:
        profile = await self.get_profile(user_id)
        present = {i.type for i in profile.items}
        links_present = bool(profile.personal.links) or "link" in present
        sections = {
            "personal": bool(profile.personal.name and profile.personal.email),
            **{t: t in present for t in COMPLETION_WEIGHTS if t not in ("personal", "link")},
            "link": links_present,
        }
        percent = sum(w for s, w in COMPLETION_WEIGHTS.items() if sections[s])
        return ProfileCompletion(
            percent=percent,
            sections=sections,
            missing=[s for s, ok in sections.items() if not ok],
        )

    # --- write --------------------------------------------------------

    async def update_personal(self, user_id: uuid.UUID, personal: PersonalInfo) -> PersonalInfo:
        await self.repo.set_personal(user_id, personal.model_dump())
        await self.session.commit()
        return personal

    async def add_item(
        self, user_id: uuid.UUID, body: ProfileItemCreate, source: Source = "manual"
    ) -> ProfileItem:
        row = await self._build_row(user_id, body, source)
        row = await self.repo.add_item(row)
        await embed_items(self.session, [row])
        await self.session.commit()
        await self.session.refresh(row)
        return ProfileItem.model_validate(row)

    async def update_item(
        self, user_id: uuid.UUID, item_id: str, body: ProfileItemUpdate
    ) -> ProfileItem:
        row = await self.repo.get_item(user_id, item_id)
        if row is None:
            raise NotFoundError(f"Profile item {item_id} not found")
        for field, value in body.model_dump(exclude_unset=True).items():
            if value is None and field not in ("start_date", "end_date"):
                raise ValidationFailed(f"{field} cannot be null")
            setattr(row, field, value)
        self._check_dates(row.start_date, row.end_date)
        row = await self.repo.save(row)
        await embed_items(self.session, [row])  # also re-embeds its bullets
        await self.session.commit()
        await self.session.refresh(row)
        return ProfileItem.model_validate(row)

    async def delete_item(self, user_id: uuid.UUID, item_id: str) -> None:
        if not await self.repo.delete_item(user_id, item_id):
            raise NotFoundError(f"Profile item {item_id} not found")
        await self.session.commit()

    async def import_draft(self, user_id: uuid.UUID, draft: ProfileDraft) -> CareerProfile:
        """Save a reviewed ProfileDraft. Parents are created before their bullets."""
        current = PersonalInfo.model_validate(await self.repo.get_personal(user_id))
        # Fill only empty personal fields: an import never overwrites what the user typed.
        merged = current.model_dump()
        for key, value in draft.personal.model_dump().items():
            if value and not merged.get(key):
                merged[key] = value
        await self.repo.set_personal(user_id, merged)

        id_map: dict[str, str] = {}
        created: list[ProfileItemRow] = []
        parents = [d for d in draft.items if d.type not in BULLET_PARENT]
        bullets = [d for d in draft.items if d.type in BULLET_PARENT]
        for d in parents + bullets:
            parent_id = None
            if d.type in BULLET_PARENT:
                if d.parent_temp_id not in id_map:
                    raise ValidationFailed(
                        f"Draft bullet {d.temp_id} points at unknown parent {d.parent_temp_id}"
                    )
                parent_id = id_map[d.parent_temp_id]
            body = ProfileItemCreate(
                type=d.type,
                parent_id=parent_id,
                **d.model_dump(include=set(ProfileItemCreate.model_fields) - {"type", "parent_id"}),
            )
            row = await self._build_row(user_id, body, "import")
            created.append(await self.repo.add_item(row))
            id_map[d.temp_id] = row.id
        await embed_items(self.session, created)
        await self.session.commit()
        return await self.get_profile(user_id)

    # --- helpers ------------------------------------------------------

    async def _build_row(
        self, user_id: uuid.UUID, body: ProfileItemCreate, source: Source
    ) -> ProfileItemRow:
        expected_parent = BULLET_PARENT.get(body.type)
        if expected_parent:
            if not body.parent_id:
                raise ValidationFailed(f"{body.type} needs a parent_id of a {expected_parent}")
            parent = await self.repo.get_item(user_id, body.parent_id)
            if parent is None or parent.type != expected_parent:
                raise ValidationFailed(
                    f"parent_id must be one of your {expected_parent} items",
                    {"parent_id": body.parent_id},
                )
        elif body.parent_id:
            raise ValidationFailed(f"{body.type} items cannot have a parent")
        self._check_dates(body.start_date, body.end_date)

        return ProfileItemRow(
            id=new_evidence_id(body.type, body.parent_id),
            user_id=user_id,
            type=body.type,
            parent_id=body.parent_id,
            text=body.text,
            data=body.data,
            skills=body.skills,
            start_date=body.start_date,
            end_date=body.end_date,
            position=body.position,
            source=source,
        )

    @staticmethod
    def _check_dates(start: str | None, end: str | None) -> None:
        # A year-only date means "some time that year": start as early, end as late
        # as possible, so "2024-05" -> "2024" is valid. YYYY-MM strings sort correctly.
        if start and end:
            s = start if len(start) == 7 else f"{start}-01"
            e = end if len(end) == 7 else f"{end}-12"
            if e < s:
                raise ValidationFailed("end_date is before start_date")
