# Setup guide: run ResumeForge on your machine with Supabase

Follow this top to bottom. It takes about 30 minutes the first time. Where it
says **report back**, send the output to the team.

> **Golden rule:** secrets (database passwords, API keys, `JWT_SECRET`) go
> **only** into `backend/.env`. That file is gitignored. Never commit it,
> never paste it in chat, never put it in a screenshot.

---

## 0. Before you start

| Tool | Version | Check with |
|---|---|---|
| Git | any recent | `git --version` |
| Python | 3.11 or newer | `python --version` |
| uv (Python package manager) | 0.5 or newer | `uv --version`. Install: <https://docs.astral.sh/uv/getting-started/installation/> |
| Node.js | 20 or newer | `node --version` |

You also need:
- **Write access to the GitHub repo.** Ashil adds you under *Settings →
  Collaborators* on <https://github.com/Ashil07/ResumeForge>. Accept the email invite.
- A **Supabase** account (<https://supabase.com>, free tier).
- A **Gemini API key** (optional but recommended): <https://aistudio.google.com/apikey>,
  free tier. Without a key the app still works, but it uses keyword rules
  instead of AI.

---

## 1. Get the code

```bash
git clone https://github.com/Ashil07/ResumeForge.git
cd ResumeForge
git config user.name "Manvith H Suvarna"
git config user.email "<your GitHub email>"
```

Read `CLAUDE.md` and `docs/01-overview.md` first. They explain what the app does
and the one rule it never breaks: no invented resume content.

---

## 2. Create TWO Supabase projects

Two projects, because **the test suite deletes every row in its database on every
run**. Never let it near real data.

| Project name | Used for | Goes into |
|---|---|---|
| `resumeforge` | the real app | `DATABASE_URL` |
| `resumeforge-test` | automated tests only | `TEST_DATABASE_URL` |

For each project:
1. Go to *New project*. Pick a region near you (e.g. Mumbai `ap-south-1`) and set a
   strong database password. Save it in a password manager.
2. When the project is ready, click **Connect** (top bar) and choose the
   **Session pooler** connection string. Port **5432**, host like
   `aws-0-<region>.pooler.supabase.com`.
   - ❌ Not the "Direct connection": it's IPv6-only on the free tier and fails on most networks.
   - ❌ Not the "Transaction pooler" (port 6543): it breaks the database driver.
3. Turn it into the format ResumeForge needs:
   - change `postgresql://` → `postgresql+asyncpg://`
   - put your real password in place of `[YOUR-PASSWORD]`
   - add `?ssl=require` at the end

   ```
   postgresql+asyncpg://postgres.abcdefghijkl:YOUR_PASSWORD@aws-0-ap-south-1.pooler.supabase.com:5432/postgres?ssl=require
   ```
   If the password contains `@ : / ? # &` or `%`, URL-encode it
   (e.g. `@` → `%40`) or pick a password without those characters.

You don't need to enable pgvector by hand: the first migration runs
`CREATE EXTENSION IF NOT EXISTS vector`.

---

## 3. Create `backend/.env`

```bash
cd backend
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Open `backend/.env` in an editor and set:

```ini
DATABASE_URL=postgresql+asyncpg://...resumeforge project...?ssl=require
TEST_DATABASE_URL=postgresql+asyncpg://...resumeforge-test project...?ssl=require
JWT_SECRET=<paste the long random string printed above>
GEMINI_API_KEY=<your Gemini key, or leave empty>
```

Leave everything else as it is. Check it's ignored. This must print `.env`:

```bash
git check-ignore .env
```

---

## 4. Install and create the tables

Still in `backend/`:

```bash
uv sync
uv run alembic upgrade head
```

The last line should end with `Running upgrade 0003 -> 0004`. In Supabase,
*Table Editor* should now show `users`, `career_profiles`, `profile_items`,
`applications`, `generation_runs`, `resume_versions` and more.

The **test** database doesn't need migrating: the tests create their own tables.

**Report back** if `alembic upgrade head` fails. The usual causes are a wrong
password, the wrong pooler, or a missing `?ssl=require`.

---

## 5. Run the tests

```bash
uv run pytest tests/unit -q        # fast, no database (should be 91 passed)
uv run pytest -q -rs               # everything, incl. ~21 tests against resumeforge-test
uv run ruff check .
```

The database tests have **never run before** (the original machine had no
working Postgres). Some may fail. That's expected and is exactly what we need to
find. **Report back** with the full output of the second command. Don't
change the tests to make them pass.

Note: lines with `s` / `SKIPPED ... not reachable` mean the test database
connection failed. Check `TEST_DATABASE_URL`.

---

## 6. Run the app

Two terminals.

**Terminal 1, backend** (in `backend/`):
```bash
uv run python -m app.serve --reload
```
You should see `Application startup complete`. Open <http://localhost:8000/docs>
for the interactive API docs. The first job analysis downloads a ~90 MB
embedding model once.

**Terminal 2, frontend** (in `frontend/`):
```bash
npm install
npm run dev
```
Open <http://localhost:3000>.

---

## 7. Try the full journey

Use a test account (any email works; nothing is sent), and **ideally a sample
resume rather than your real one** while testing.

1. **Register**. You land on *My Career Profile*.
2. **Import a resume** (PDF or DOCX). Review the parsed items, fix mistakes, save.
3. Add a project bullet or two by hand.
4. **Job Analysis**: paste a real job posting and click Analyse. Check the
   Matched / Partial / Missing list and expand some evidence.
5. **Generate tailored resume**. Watch the agent timeline. Answer the gap
   questions honestly (try one "Yes" attached to a project).
6. Review the draft. Hover bullets to see their evidence IDs. Try *Request
   changes* with "make it one page", then **Approve**.
7. In *Saved versions*: edit a bullet (creates v2), then **Export** and
   **Download PDF / DOCX**. Open the PDF.
8. **History**: change the application's status.

**Report back** for each step: did it work, and what looked wrong or confusing?
Include screenshots of the UI, but **never** of `.env` or terminal lines showing URLs
with passwords. Include the `X-Request-ID` from the browser's network tab
(response headers) for anything that errored. It ties the error to the backend log line.

---

## 8. Committing your changes

```bash
git checkout -b <short-branch-name>     # e.g. fix/supabase-tests
git add -A
git status                              # make sure backend/.env is NOT listed
git commit -m "fix: ..."                # Conventional Commit prefixes, see CLAUDE.md
git push -u origin <short-branch-name>
```
Then open a Pull Request on GitHub. Don't push straight to `main`.

---

## Troubleshooting

| Symptom | Fix |
|---|---|
| `password authentication failed` | Wrong password in the URL, or an unencoded special character |
| `connection refused` / timeout | Using the Direct connection or port 6543: switch to the Session pooler, port 5432 |
| `SSL` errors | `?ssl=require` missing from the URL |
| Backend won't start: checkpointer error | Same URL problems: the LangGraph checkpointer connects at startup |
| `Psycopg cannot use the 'ProactorEventLoop'` (Windows) | You started plain `uvicorn`. Use `uv run python -m app.serve` instead |
| Frontend shows "Failed to fetch" | Backend not running on port 8000, or a `CORS_ORIGINS` mismatch |
| `429 Too many requests` | Rate limits (see `docs/02-architecture.md`). Wait for `Retry-After`, or set `RATE_LIMIT_ENABLED=false` in `.env` while testing |
| Job analysis says "keyword rules (no LLM key set)" | `GEMINI_API_KEY` empty, or the backend wasn't restarted after editing `.env` |
| PDF shows boxes instead of letters | Known limit: the PDF font is Latin-only for now |
