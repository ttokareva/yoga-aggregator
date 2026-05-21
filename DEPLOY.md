# Production launch — «Йога рядом»

Recommended host: **[Render.com](https://render.com)** (HTTPS, PostgreSQL, works from Russia without VPN).

---

## What gets deployed

| Service | Role |
|---------|------|
| **yoga-db** | PostgreSQL database |
| **yoga-api** | FastAPI backend (`/api/...`) |
| **yoga-web** | Next.js site (public URL) |
| **yoga-crawl-weekly** | Crawler cron (Sundays 04:00 UTC) |

Config file: `render.yaml` (Blueprint).

---

## Step 1 — Push code to GitHub

```bash
cd yoga-aggregator

# If git was broken or never committed:
rm -rf .git
git init
git add .
git commit -m "Yoga aggregator production"

# GitHub CLI (logged in: gh auth login)
gh repo create yoga-aggregator --public --source=. --remote=origin --push
```

Without `gh`:

1. Create an empty repo on GitHub, e.g. `yoga-aggregator`.
2. Run:

```bash
git remote add origin https://github.com/YOUR_USER/yoga-aggregator.git
git branch -M main
git push -u origin main
```

**Check:** `node_modules/`, `.next/`, `backend/.venv/` must **not** be in the repo (they are in `.gitignore`).

---

## Step 2 — Deploy on Render (Blueprint)

1. Open [dashboard.render.com](https://dashboard.render.com) and sign in.
2. **New** → **Blueprint**.
3. Connect GitHub and select the `yoga-aggregator` repository.
4. Render detects `render.yaml` → **Apply**.
5. Wait until all services are **Live** (first build ~10–20 min).

Render sets automatically:

- `DATABASE_URL` on API and cron
- `NEXT_PUBLIC_API_URL` on the frontend (API URL)
- `CORS_ORIGINS` on the API (frontend URL)
- `ADMIN_KEY` on the API (random secret)

---

## Step 3 — Fill schedule data (first time)

The DB starts empty of classes until the crawler runs once.

**Option A — Render Shell (yoga-api service → Shell):**

```bash
python -m app.cron_weekly
```

Takes ~15–30 minutes (HTTP checks for all cities).

**Option B — curl from your machine:**

1. Render → **yoga-api** → **Environment** → copy `ADMIN_KEY`.
2. Copy the API URL (e.g. `https://yoga-api-xxxx.onrender.com`).

```bash
curl -X POST "https://yoga-api-xxxx.onrender.com/api/admin/crawl" \
  -H "X-Admin-Key: YOUR_ADMIN_KEY"
```

---

## Step 4 — Verify

| Check | URL |
|-------|-----|
| Site | **yoga-web** → open `RENDER_EXTERNAL_URL` |
| API health | `https://yoga-api-xxxx.onrender.com/api/health` |
| API docs | `.../docs` |
| Cities | `.../api/cities` (should list 12 cities) |

Open the site → pick a city → classes should appear.

---

## Production URLs

After deploy, in the Render dashboard:

- **Public site:** service **yoga-web** → top URL.
- **API:** service **yoga-api** → top URL.

Optional: add a custom domain in Render → **Settings** → **Custom Domains** (for `yoga-web` and/or `yoga-api`).

---

## Environment variables (reference)

| Variable | Service | Description |
|----------|---------|-------------|
| `DATABASE_URL` | api, cron | Postgres (set by Render) |
| `NEXT_PUBLIC_API_URL` | web | API URL with `https://` (build time) |
| `CORS_ORIGINS` | api | Frontend URL |
| `ADMIN_KEY` | api | Secret for `POST /api/admin/crawl` |
| `CRAWL_INTERVAL_DAYS` | cron | Default 7 (weekly job in `render.yaml`) |

Manual override only if Blueprint linking fails: set `CORS_ORIGINS` and `NEXT_PUBLIC_API_URL` to the real `https://...onrender.com` URLs, then **Redeploy** the web service (frontend bakes API URL at build time).

---

## Free tier notes

- Services **sleep** after ~15 min idle; first visit may take **30–60 s**.
- For always-on production, use a paid Render plan or a VPS (below).

---

## Alternative — VPS / Docker (Russia-friendly hosts)

On a server with Docker (Timeweb, Selectel, etc.):

```bash
cd yoga-aggregator
cp .env.example .env
# Edit .env: CORS_ORIGINS=https://your-domain.com

docker compose up -d --build
docker compose exec api python -m app.db.seed
docker compose exec api python -m app.cron_weekly
```

Expose ports **3000** (web) and **8000** (api), or put **nginx** in front with TLS.

---

## Local development (not production)

```bash
cd yoga-aggregator
./scripts/start-local.sh
```

- Site: http://localhost:3000  
- API: http://localhost:8000/docs  
- DB: SQLite file `backend/yoga_local.db`

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Empty class list | Run Step 3 (`cron_weekly` or admin crawl) |
| Frontend cannot reach API | Check `NEXT_PUBLIC_API_URL`, redeploy **yoga-web** |
| CORS error in browser | Set `CORS_ORIGINS` to exact frontend URL on **yoga-api** |
| Slow first load | Free tier cold start; wait or upgrade plan |
| `git commit` hangs | Ensure `node_modules` and `.venv` are not staged |
