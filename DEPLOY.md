# Production deploy (no cron)

Two options: **full website** (frontend + API + database) or **frontend only**.

---

## Option 1 — Full website on Render (recommended)

Deploys: PostgreSQL + FastAPI API + Next.js site. **No scheduled crawler.**

### 1. Push to GitHub

```bash
cd yoga-aggregator

rm -rf .git   # only if git was never set up correctly
git init
git add .
git commit -m "Yoga aggregator production"

gh auth login   # if needed
gh repo create yoga-aggregator --public --source=. --remote=origin --push
```

Without GitHub CLI: create repo on GitHub, then:

```bash
git remote add origin https://github.com/YOUR_USER/yoga-aggregator.git
git branch -M main
git push -u origin main
```

Do **not** commit `node_modules/`, `.next/`, or `backend/.venv/` (listed in `.gitignore`).

### 2. Create services on Render

1. [dashboard.render.com](https://dashboard.render.com) → **New** → **Blueprint**
2. Connect repo `yoga-aggregator`
3. Render reads `render.yaml` and creates:
   - **yoga-db** — PostgreSQL
   - **yoga-api** — backend
   - **yoga-web** — public site
4. Click **Apply** and wait until all three are **Live** (~10–20 min first time)

Env vars are wired automatically (`DATABASE_URL`, `NEXT_PUBLIC_API_URL`, `CORS_ORIGINS`, `ADMIN_KEY`).

### 3. Load class data (manual, one time)

The database has cities/studios from seed, but **schedules** need a one-off crawl:

**Render → yoga-api → Shell:**

```bash
python -m app.cron_weekly
```

(~15–30 min), **or** from your laptop:

```bash
curl -X POST "https://YOUR-yoga-api.onrender.com/api/admin/crawl" \
  -H "X-Admin-Key: YOUR_ADMIN_KEY"
```

(`ADMIN_KEY` is in **yoga-api** → **Environment**.)

To refresh data later, run the same command again — there is **no automatic cron**.

### 4. Check

| What | Where |
|------|--------|
| **Your site** | **yoga-web** → URL at top |
| API docs | `https://yoga-api-….onrender.com/docs` |
| Health | `…/api/health` |

Open the site → choose a city → classes should list.

### 5. Custom domain (optional)

Render → **yoga-web** → **Settings** → **Custom Domains**.

If the API URL changes, set `NEXT_PUBLIC_API_URL` on **yoga-web** and **Redeploy** (value is baked in at build time).

---

## Option 2 — Frontend only on Vercel

No database, no API on the server. City list works; **schedules do not** until you add an API URL.

See **[DEPLOY-FRONTEND.md](./DEPLOY-FRONTEND.md)**.

Summary:

1. [vercel.com/new](https://vercel.com/new) → import repo
2. **Root Directory:** `frontend`
3. Deploy
4. Later: `NEXT_PUBLIC_API_URL` = your API URL → Redeploy

---

## Option 3 — VPS with Docker (no cron)

```bash
cd yoga-aggregator
cp .env.example .env
# Set CORS_ORIGINS=https://your-domain.com

docker compose up -d --build db api web
# Do NOT start the scheduler service

docker compose exec api python -m app.db.seed
docker compose exec api python -m app.cron_weekly   # manual, when you want data
```

Put nginx + TLS in front of ports 3000 (web) and 8000 (api).

---

## Environment variables

| Variable | Service | Notes |
|----------|---------|--------|
| `DATABASE_URL` | api | Auto on Render |
| `NEXT_PUBLIC_API_URL` | web | API `https://…` URL; rebuild web after change |
| `CORS_ORIGINS` | api | Frontend `https://…` URL |
| `ADMIN_KEY` | api | For `POST /api/admin/crawl` only |

---

## Free tier

Render free services **sleep** when idle; first visit after sleep can take **30–60 seconds**.

---

## Troubleshooting

| Issue | Fix |
|-------|-----|
| No classes | Run Step 3 (manual crawl) |
| CORS error | Set `CORS_ORIGINS` on api to exact frontend URL |
| Frontend can’t reach API | Fix `NEXT_PUBLIC_API_URL`, redeploy **yoga-web** |
| Want automatic weekly crawl | Optional file `render.with-cron.yaml` (add cron service yourself) |

---

## Local dev (not production)

```bash
./scripts/start-local.sh
```

Site: http://localhost:3000 · API: http://localhost:8000/docs
