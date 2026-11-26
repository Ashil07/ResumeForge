# 07 — Planned REST API

Base path `/api/v1`. ✅ = implemented. JSON in/out, JWT bearer auth. FastAPI generates the live
OpenAPI docs at `/docs` once implemented; this page is the design contract.

## Auth
| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/register` | Create account ✅ |
| POST | `/auth/login` | Get access token ✅ |
| GET | `/auth/me` | Current user ✅ |

## Career profile
| Method | Path | Purpose |
|---|---|---|
| GET | `/profile` | Full `CareerProfile` ✅ |
| PUT | `/profile/personal` | Update personal info ✅ |
| POST | `/profile/items` | Add an item (embeds it) ✅ |
| PATCH | `/profile/items/{id}` | Edit an item (re-embeds it) ✅ |
| DELETE | `/profile/items/{id}` | Delete an item and its vectors ✅ |
| POST | `/profile/import` | Upload a PDF/DOCX → `ProfileDraft` (not saved) ✅ |
| POST | `/profile/import/confirm` | Save reviewed draft items ✅ |
| GET | `/profile/completion` | Completion % by section ✅ |

## Applications & job analysis
| Method | Path | Purpose |
|---|---|---|
| POST | `/applications` | Create from `{company?, role?, jd_text}` ✅ |
| POST | `/applications/from-file` | Create from a JD PDF/DOCX (multipart) ✅ |
| GET | `/applications` | List (Application History) ✅ |
| GET | `/applications/{id}` | Detail incl. status ✅ |
| PATCH | `/applications/{id}` | Update status/notes ✅ |
| DELETE | `/applications/{id}` | Delete with versions and files ✅ |
| POST | `/applications/{id}/analyze` | Run JD analysis → retrieval → gap report and store it on the application ✅ |

## Generation runs (LangGraph)
| Method | Path | Purpose |
|---|---|---|
| POST | `/applications/{id}/generate` | Start a run. The response **is** the SSE stream ✅ |
| POST | `/runs/{run_id}/resume` | `{gap_answers: [...]}` or `{review: {action, feedback}}`. The response is the SSE stream ✅ |
| GET | `/runs/{run_id}` | Snapshot: status, pending interrupt, draft, validation, ATS, removed bullets ✅ |
| GET | `/applications/{id}/runs` | Runs for an application ✅ |

SSE events: `node` `{node, summary}` · `needs_input` (the interrupt payload) ·
`error` · `state` (a `RunView`, always last). Streaming is done with **POST**,
not a separate `GET /events`, so one request both starts the work and carries
its progress, with no in-memory broker. The browser reads it with `fetch`.
| POST | `/runs/{run_id}/bullets/{bullet_id}/improve` | Scoped rewrite of one bullet |
| POST | `/runs/{run_id}/sections/{name}/regenerate` | Scoped section regeneration |

## Versions & export
| Method | Path | Purpose |
|---|---|---|
| GET | `/applications/{id}/versions` | List resume versions/revisions ✅ |
| GET | `/versions/{vid}` | Draft, ATS report, validation, and whether the profile has changed since ✅ |
| POST | `/versions/{vid}/edit` | `{edits: [{bullet_id, text \| delete}]}` creates a **new** revision ✅ |
| GET | `/versions/{vid}/diff?against={vid2}` | Bullet-level revision diff ✅ |
| POST | `/versions/{vid}/export` | Render PDF + DOCX, run the parseability check, freeze the revision ✅ |
| GET | `/versions/{vid}/files/{pdf\|docx}` | Download ✅ |

An approved run creates a version automatically. Unsupported **AI-written**
bullets block export (409). Your own edits are flagged, not blocked.

## Account
| Method | Path | Purpose |
|---|---|---|
| POST | `/auth/me/delete` | `{password}`: delete the account, all data and checkpoint threads ✅ |

## Errors
Standard shape: `{"error": {"code": "GAP_INPUT_REQUIRED", "message": "...", "details": {}}}`.
Use 422 for validation, 409 for conflicts (e.g. exporting unsupported AI bullets), and **429 `RATE_LIMITED`** with a `Retry-After` header when a limit is hit (see the rate-limiting section in `02-architecture.md`).
