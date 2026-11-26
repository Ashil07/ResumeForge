# Frontend (Next.js)

## Stack
Next.js (App Router) + React + TypeScript · Tailwind CSS · a component library
such as shadcn/ui · TanStack Query for server state · `EventSource` for SSE
progress streams.

## Pages → routes

| Page | Route | Main components |
|---|---|---|
| Dashboard | `/` | Applications summary, recent resumes, profile completion ring |
| My Career Profile | `/profile` | Section tabs, item editors, resume import dialog with parsed-field review |
| Job Analysis | `/jobs/new`, `/jobs/[id]` | JD paste/upload, requirement checklist with Matched/Partial/Missing chips and evidence popovers |
| Resume Studio | `/studio/[applicationId]` | Chat panel, block editor, diff view, approve/export |
| ATS Analysis | `/studio/[applicationId]/ats` | Score gauge, per-check breakdown, missing keywords, fixes |
| Application History | `/history` | Table of applications, status, versions, downloads |

## Talking to the backend
- REST for CRUD (see [../07-api.md](../07-api.md)).
- A generation run streams events over SSE:
  `node_started`, `node_finished`, `needs_input` (gap questions), `draft_ready`,
  `score_updated`, `completed`, `error`.
- The UI renders a live "agent timeline" from these events — great for demos and debugging.

## Principles
- No business logic or LLM calls in the browser.
- Always show *why*: evidence source on hover, reasons on every validation flag,
  breakdown next to every score.
- Show the score as an **estimate** ("Estimated ATS compatibility"), never "Pass/Fail".
