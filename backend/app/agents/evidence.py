"""Helpers shared by the writer and the fact validator: what does an evidence ID say?"""

from app.models.profile import CareerProfile, ProfileItem

PERSONAL_PREFIX = "personal:"  # e.g. "personal:headline" cites the user's own headline


class EvidenceIndex:
    def __init__(self, profile: CareerProfile):
        self.profile = profile
        self.items: dict[str, ProfileItem] = {i.id: i for i in profile.items}
        self.skill_names = [i.text for i in profile.items if i.type == "skill"]

    def exists(self, evidence_id: str) -> bool:
        if evidence_id.startswith(PERSONAL_PREFIX):
            field = evidence_id.removeprefix(PERSONAL_PREFIX)
            return bool(getattr(self.profile.personal, field, None))
        return evidence_id in self.items

    def text(self, evidence_id: str) -> str:
        """Everything the cited item (with its parent's context) actually states."""
        if evidence_id.startswith(PERSONAL_PREFIX):
            return str(
                getattr(self.profile.personal, evidence_id.removeprefix(PERSONAL_PREFIX), "") or ""
            )
        item = self.items.get(evidence_id)
        if item is None:
            return ""
        parts = [item.text, *item.skills]
        details = item.data.get("details")
        if isinstance(details, list):
            parts += [str(d) for d in details]
        parent = self.items.get(item.parent_id) if item.parent_id else None
        if parent is not None:
            parts += [parent.text, *parent.skills]
        return " ".join(parts)

    def cited_text(self, evidence_ids: list[str]) -> str:
        return " ".join(self.text(e) for e in evidence_ids)


def format_dates(item: ProfileItem) -> str | None:
    def fmt(d: str | None) -> str | None:
        if not d:
            return None
        if len(d) == 7:
            y, m = d.split("-")
            return [
                "Jan",
                "Feb",
                "Mar",
                "Apr",
                "May",
                "Jun",
                "Jul",
                "Aug",
                "Sep",
                "Oct",
                "Nov",
                "Dec",
            ][int(m) - 1] + f" {y}"
        return d

    start, end = fmt(item.start_date), fmt(item.end_date)
    if item.data.get("current"):
        end = "Present"
    if start and end:
        return f"{start} – {end}"
    return start or end
