# Deploying ResumeForge

**Frontend → Vercel, backend → Railway, database → Supabase** (the same project you use
locally). Takes about an hour the first time, mostly build time.

```
browser ──► Vercel (Next.js) ──► Railway (FastAPI + LangGraph) ──► Supabase (Postgres + pgvector)
                                          └──► Gemini API
```

> **Secrets** (database URL, `JWT_SECRET`, API keys) are typed into the Railway and
> Vercel dashboards only. Never commit them, paste them in chat, or put them in screenshots.

Why Railway: it doesn't sleep (Render's free tier sleeps after 15 minutes, so the
first request takes ~1 minute), it has enough memory for the embedding model
(~350–450 MB in use), and it streams Server-Sent Events, which Resume Studio needs.

---

## 0. Before you start

- The code is on GitHub (`Ashil07/ResumeForge`, branch `main`).
- Your Supabase **app** project is at the latest schema. Check with `uv run alembic
  current` locally: it should print `0004 (head)`. If not, run `uv run alembic upgrade head`.
  Deploying never runs migrations automatically.
- You have the Supabase **Session pooler** URL in the
  `postgresql+asyncpg://…:5432/postgres?ssl=require` format (see `SETUP.md`, step 2).

---

## 1. Backend on Railway

1. Go to <https://railway.com> and sign in with GitHub.
2. **New project** → **Deploy from GitHub repo** → `Ashil07/ResumeForge`.
3. Open the service, then **Settings**:
   - **Root Directory:** `backend`
   - **Config-as-code / Railway config file:** `backend/railway.json`. It tells Railway to
     use the Dockerfile and health-check `/api/v1/health`.
4. Open **Variables** and add:

   | Name | Value |
   |---|---|
   | `DATABASE_URL` | your Supabase Session pooler URL (`postgresql+asyncpg://…?ssl=require`) |
   | `JWT_SECRET` | a **new** value: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
   | `GEMINI_API_KEY` | your Gemini key |
   | `TRUST_PROXY_HEADERS` | `true` |
   | `CORS_ORIGINS` | `["http://localhost:3000"]` for now (updated in step 3) |

   Already set by the Dockerfile, so don't add them: `ENVIRONMENT=production`,
   `LOG_FORMAT=json`, `HOST=0.0.0.0`. Railway sets `PORT`.
   With `ENVIRONMENT=production` the app **refuses to start** if `JWT_SECRET` is missing
   or still `change-me`. That's on purpose.
5. **Deploy.** The first build takes 5–10 minutes: it installs dependencies and bakes
   the embedding model into the image.
6. **Settings → Networking → Generate Domain.** You get something like
   `resumeforge-api-production.up.railway.app`.
7. Check `https://<railway-domain>/api/v1/health`. It should return `{"status":"ok"}`.

---

## 2. Frontend on Vercel

1. Go to <https://vercel.com>, sign in with GitHub, then **Add New → Project** → `Ashil07/ResumeForge`.
2. **Root Directory:** `frontend`. The framework (Next.js) is detected automatically.
3. **Environment Variables:**

   | Name | Value |
   |---|---|
   | `NEXT_PUBLIC_API_URL` | `https://<railway-domain>/api/v1` |

   It's built into the JavaScript at build time, so set it **before** deploying. If you
   change it later, redeploy.
4. **Deploy.** You get something like `resumeforge.vercel.app`.

---

## 3. Connect them (CORS)

Back in Railway → **Variables**, set:

```
CORS_ORIGINS=["https://resumeforge.vercel.app"]
```

Use your exact Vercel URL with `https://` and no trailing slash. To also allow local
development: `["https://resumeforge.vercel.app","http://localhost:3000"]`. Railway
redeploys automatically.

---

## 4. Smoke test on the live site

1. Open the Vercel URL. The landing page should animate in light and dark.
2. **Register** a test account, then **import** a sample resume (`backend/tests/fixtures/sample_resume.txt`
   saved as a Word file works).
3. **Jobs** → paste `backend/tests/fixtures/sample_jd.txt` → **Analyse**. The
   progress panel should show, then the highlighted job description.
4. **Write tailored resume**. The agent graph should update live. Answer the gap
   questions, then **Approve**.
5. **Download → PDF** and **Word**.
6. **Career profile → Delete account** to remove the test data.

Each request has an `X-Request-ID` header (browser devtools → Network). Search the
Railway logs for it to find that request's log lines.

---

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| Railway deploy fails on health check | Usually the database: wrong `DATABASE_URL`, the Direct connection instead of the Session pooler, or a missing `?ssl=require`. Check the deploy logs |
| `RuntimeError: JWT_SECRET must be set in production` | Add `JWT_SECRET` in Railway Variables |
| The browser says **CORS** / "Failed to fetch" | `CORS_ORIGINS` doesn't exactly match the Vercel URL (scheme, no trailing slash), or `NEXT_PUBLIC_API_URL` is wrong. Redeploy Vercel after changing it |
| Studio progress doesn't stream | Something between you and Railway is buffering. The API sends `X-Accel-Buffering: no`. Test without VPNs or ad-blockers |
| Jobs say "keyword rules" / drafts use "your own bullets" | Gemini failed or was rate-limited (free tier). The app falls back safely. Check the logs for `failed:` lines; a paid key removes the limit |
| `too many clients` from Postgres | Supabase pooler limit. Lower `DB_POOL_SIZE` / `DB_MAX_OVERFLOW` (defaults 5/5) |
| Out-of-memory restarts | Raise the Railway service memory to 1 GB |

## Notes

- **One instance only.** Rate limits are counted in process memory; scaling to several
  replicas needs a Redis-backed limiter (`docs/02-architecture.md`).
- **Shared database.** Local development and production use the same Supabase project
  unless you create a separate one, so accounts made locally work online too.
- **Rollbacks:** Railway and Vercel both keep previous deployments, and you can redeploy any
  of them from their dashboards.
