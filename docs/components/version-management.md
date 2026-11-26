# Version Management & Application History (Feature G)

## What it does
Every job application gets its own resume version; the master profile is never
changed by tailoring. Users can see where they applied and with which resume.

## Model
```
User ─┬─ CareerProfile (1)
      └─ Application (many)  ── company, role, jd_text, status, applied_at
              └─ ResumeVersion (many) ── revision 1..n, draft JSON, ats report,
                                         profile_snapshot_hash, files
```

| Application | Resume |
|---|---|
| Google ML Internship | v1 (rev 3 exported) |
| Amazon SDE Internship | v2 |
| Startup AI Engineer | v4 |

## Rules
- A version stores the **full draft JSON with evidence IDs** plus a hash of the
  profile at generation time, so you can tell if the profile changed since.
- Exported revisions are immutable; further edits create a new revision.
- Application `status`: draft → applied → interviewing → offer / rejected
  (manual for now; n8n automation is future scope).
- "Duplicate as starting point" lets a user tailor a similar job faster.

## How to test
Creating a version never mutates the profile (assert profile hash unchanged);
revisions increment; deleting an application deletes its versions and files.

## As implemented (Phase 4)

| Piece | Where |
|---|---|
| Table | `resume_versions` (migration 0004): draft, validation and ATS JSON, `profile_hash`, `revision`, `origin` (`approved_run` \| `user_edit`), `parent_version_id`, and the PDF/DOCX bytes (deferred columns) |
| Logic | `backend/app/services/versions.py`. Pure helpers `apply_edits` and `diff_drafts` are unit-tested |
| Creation | `RunService._finish` saves a version when a run is approved. Idempotent per run |
| Edits | Each save creates a new revision, re-validated against the **current** profile and re-scored against the JD. Evidence IDs are kept, and the bullet is marked `origin: user_edit` |
| Truthfulness | Unsupported AI bullets block export. Unsupported user edits are flagged in red: you're the authority on your own facts, but you're prompted to add them to the profile |
| Profile drift | `profile_changed_since` compares the stored hash with the current profile |
| UI | *Resume Studio* version panel, and the *Application History* page (`/history`) |
