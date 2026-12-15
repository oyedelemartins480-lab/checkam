# Deployment (free tiers)

## 1. Database: Supabase
1. Create a project at supabase.com.
2. In Project Settings > Database, copy the connection string.
3. That's your `DATABASE_URL`. Paste it as it is.
   Tables are created automatically on first start.

## 2. API: Vercel
1. On vercel.com, go to Add New > Project, import the repo, and set Root Directory to `backend`.
2. Set the environment variables:
   - `CORS_ORIGINS`: the web app's address, e.g. `https://checkam.vercel.app`
   - `DATABASE_URL`: from step 1. On Vercel, use Supabase's "Transaction pooler" string.
   - `ADMIN_TOKEN` and `HASH_SALT`: two long random strings
   - optional: `GOOGLE_SAFE_BROWSING_KEY`, `OPENROUTER_API_KEY`, `API_KEYS`, `CONTACT_EMAIL`
3. Deploy, then open `https://YOUR-API.vercel.app/v1/meta`. `reports_open` turns `true` once the database is connected.

Scam feeds are downloaded at each build, so redeploy to refresh them.

## 2b. Or on Render
1. Push this repo to GitHub.
2. On render.com, go to New > Blueprint and pick the repo. It reads `render.yaml`.
3. Set the environment variables:
   - `DATABASE_URL` (from step 1)
   - `CORS_ORIGINS` (your Vercel URL, e.g. `https://checkam.vercel.app`)
   - optional: `GOOGLE_SAFE_BROWSING_KEY`, `OPENROUTER_API_KEY`, `API_KEYS`
   - `ADMIN_TOKEN` and `HASH_SALT` are generated for you
4. Open `https://YOUR-API.onrender.com/docs` to check it's running.

Render's free plan sleeps after inactivity, so the first check after a quiet spell takes ~30 s. Upgrade, or ping
`/health` every 10 minutes, before a demo.

## 3. Feeds refresh
Add a Render Cron Job (or GitHub Action) running hourly:
```
cd backend && python -m scripts.refresh_feeds
```
Feeds are written to local disk. On Render's free web service, disk resets on each deploy, so run the refresh on
startup too, or store feed entries in the database once you outgrow this.

## 4. Web app: Vercel
1. On vercel.com, go to Add New > Project and import the repo.
2. Set Root Directory to `frontend`.
3. Add the environment variable `NEXT_PUBLIC_API_URL=https://YOUR-API-ADDRESS`.
4. Deploy. Then add the Vercel URL to the API's `CORS_ORIGINS`.

## 5. Custom domain (later)
Point `checkam.ng` (or your chosen domain) at Vercel, and `api.checkam.ng` at Render.
Update both env vars.
