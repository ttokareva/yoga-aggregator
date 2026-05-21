# Deploy frontend only (Vercel)

The site works without the API for **city selection** (12 cities from built-in fallback). Class schedules require the API — connect it later via `NEXT_PUBLIC_API_URL`.

## Option A — Vercel website (easiest)

1. Push the repo to GitHub (see `DEPLOY.md` step 1).
2. Go to [vercel.com/new](https://vercel.com/new) → import your repo.
3. **Root Directory:** `frontend` (important).
4. **Environment variables** (optional for now):
   - Leave empty, or set `NEXT_PUBLIC_API_URL` when the API exists (e.g. `https://yoga-api-xxxx.onrender.com`).
5. Click **Deploy**.

Your site: `https://your-project.vercel.app`

## Option B — Vercel CLI

```bash
cd yoga-aggregator/frontend
npm install
npx vercel login
npx vercel --prod
```

Follow prompts; project root must be the `frontend` folder.

To add the API URL later:

```bash
npx vercel env add NEXT_PUBLIC_API_URL production
# paste https://your-api-host
npx vercel --prod
```

## After the API is deployed

1. Set `NEXT_PUBLIC_API_URL` in Vercel → Project → Settings → Environment Variables.
2. **Redeploy** (Deployments → … → Redeploy) so the build picks up the new URL.

## Local check before deploy

```bash
cd frontend
npm install
npm run build
npm start
```

Open http://localhost:3000
