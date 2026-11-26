import pytest

from app.agents.nodes.ats_scorer import with_check
from app.core.errors import ValidationFailed
from app.models.resume import ATSCheck, ATSReport, ResumeDraft
from app.models.versions import EditRequest
from app.services.versions import apply_edits, diff_drafts, profile_hash

DRAFT = ResumeDraft.model_validate(
    {
        "summary": {"id": "summary", "text": "Summary text", "evidence_ids": ["x"]},
        "sections": [
            {
                "name": "Projects",
                "entries": [
                    {
                        "item_id": "p",
                        "title": "P",
                        "bullets": [
                            {"id": "b1", "text": "First", "evidence_ids": ["p.b1"]},
                            {"id": "b2", "text": "Second", "evidence_ids": ["p.b2"]},
                        ],
                    }
                ],
            }
        ],
    }
)


def test_apply_edits_changes_deletes_and_marks_origin():
    out = apply_edits(
        DRAFT,
        EditRequest(
            edits=[
                {"bullet_id": "b1", "text": "First, reworded"},
                {"bullet_id": "b2", "delete": True},
            ]
        ),
    )
    bullets = out.bullets()
    assert [(b.id, b.text, b.origin) for b in bullets[1:]] == [
        ("b1", "First, reworded", "user_edit")
    ]
    assert bullets[1].evidence_ids == ["p.b1"]  # provenance is kept
    assert DRAFT.bullets()[1].text == "First"  # the original is never mutated


def test_apply_edits_rejects_unknown_ids_and_empty_text():
    with pytest.raises(ValidationFailed):
        apply_edits(DRAFT, EditRequest(edits=[{"bullet_id": "nope", "text": "x"}]))
    with pytest.raises(ValidationFailed):
        apply_edits(DRAFT, EditRequest(edits=[{"bullet_id": "b1", "text": "  "}]))


def test_diff_drafts():
    after = apply_edits(
        DRAFT,
        EditRequest(
            edits=[{"bullet_id": "b1", "text": "New"}, {"bullet_id": "summary", "delete": True}]
        ),
    )
    changes = {(d.bullet_id, d.change) for d in diff_drafts(DRAFT, after)}
    assert changes == {("b1", "changed"), ("summary", "removed")}


def test_with_check_completes_the_score():
    report = ATSReport(
        total=80,
        checks=[
            ATSCheck(name="keyword_match", label="k", score=0.8, weight=0.35),
            ATSCheck(name="parseability", label="p", score=None, weight=0.15),
        ],
    )
    done = with_check(report, ATSCheck(name="parseability", label="p", score=1.0, weight=0.15))
    assert done.total == round(100 * (0.35 * 0.8 + 0.15) / 0.5)


def test_profile_hash_changes_with_content():
    base = {
        "personal": {},
        "items": [
            {
                "id": "a",
                "type": "skill",
                "text": "Python",
                "parent_id": None,
                "skills": [],
                "start_date": None,
                "end_date": None,
                "data": {},
                "position": 0,
                "source": "manual",
                "created_at": "2026-01-01T00:00:00Z",
                "updated_at": "2026-01-01T00:00:00Z",
            }
        ],
    }
    changed = {**base, "items": [{**base["items"][0], "text": "Python 3"}]}
    assert profile_hash(base) != profile_hash(changed)
