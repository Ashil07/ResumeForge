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
