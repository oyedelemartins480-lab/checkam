# Checkam

[![CI](https://github.com/oyedelemartins480-lab/checkam/actions/workflows/ci.yml/badge.svg)](https://github.com/oyedelemartins480-lab/checkam/actions/workflows/ci.yml)

**Before you click, check am.** Paste a link or a whole SMS/WhatsApp message and find out in a few seconds
whether it's a scam, and why, in English or Nigerian Pidgin.

Built for Nigeria: fake bank alerts, BVN/NIN "update" scams, fake government grants, giveaways, loans,
jobs, Ponzi schemes and fake app downloads.

![Checkam home screen](docs/screenshots/home-mobile.png)

## What's in this MVP

| Part | What it does |
| --- | --- |
| **Web app** (`frontend/`, Next.js) | Checker with verdict screen, Report a scam, Scam trends, API docs, appeal form, privacy and terms. Installable (PWA) and shows up in Android's share menu. |
| **API** (`backend/`, FastAPI) | `POST /v1/check` runs the 4-layer engine. Also: reports, review queue, appeals, trends. Docs at `/docs`. |
| **Verdict engine** | 1. Known-bad lists · 2. Warning-sign rules · 3. Small ML model · 4. Plain-language explainer (AI or template) |
| **ML model** (`backend/ml/`) | Gradient-boosted trees on 22 URL features, plus training scripts. |
| **Saved verdicts** | Each link and scam website is fully checked once. Repeats answer in ~5 ms, every new link on a known scam website is flagged instantly, and answers expire (dangerous after 30 days, safe after 3). |

Not in this MVP (next phases in the PRD): WhatsApp bot, Voice mode, Android default-browser app.

## Run it locally

You need Python 3.11+ and Node 20+.

```bash
# 1. API
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000              # http://localhost:8000/docs

# 2. Web app (new terminal)
cd frontend
npm install
cp .env.example .env.local
npm run dev                                            # http://localhost:3000
```

Run the tests: `cd backend && pytest`. Check the frontend: `cd frontend && npm run lint && npm run typecheck && npm run build`.
With both servers running, `bash scripts/smoke.sh` checks real links and messages end to end. GitHub Actions runs
all three on every push.

## How well it performs

Measured on one small server with SQLite and network lookups failing fast:

| What | Result |
| --- | --- |
| New link, full check | ~290 ms median |
| Repeat link (saved answer) | ~5 ms median |
| 1,000 checks at the same moment | no errors, ~100–200 checks per second |
| 100 people checking the same brand-new link at once | no errors, counted exactly |

Live network lookups (redirects, domain age, Safe Browsing) add up to a few seconds for a brand-new link. Repeats
skip them entirely.

## Before you launch

- [ ] **Retrain the ML model on real data.** The shipped model uses synthetic seed data. See `backend/ml/README.md`.
- [ ] **Collect 300 real Nigerian scam messages** and add confirmed domains to `backend/app/data/blocklist.txt`.
  Remove the three example domains in that file.
- [ ] **Schedule the feed refresh** (`python -m scripts.refresh_feeds`) hourly.
- [ ] **Get a Google Safe Browsing key** and, optionally, an OpenRouter key for AI explanations.
- [ ] **Set strong `ADMIN_TOKEN` and `HASH_SALT`** values.
- [ ] **Have a lawyer review** `/privacy` and `/terms`, and register the business with CAC.
- [ ] **Test the warning screen with 10 real parents.**
- [ ] Replace `frontend/public/images/share-sheet.svg` with a real screenshot, and set
      `NEXT_PUBLIC_CONTACT_EMAIL` (web) and `CONTACT_EMAIL` (API) if your contact address changes.

## Deploy (free tiers)

- **API:** Vercel. Import the repo, set the root directory to `backend`, and add `CORS_ORIGINS` (the web app's
  address) and `DATABASE_URL` (Supabase Postgres). Without a database, checks work but reports, appeals and
  trends stay closed. Render also works, using `render.yaml`.
- **Web app:** Vercel. Import the repo again, set the root directory to `frontend`, and add `NEXT_PUBLIC_API_URL`.
- Details: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

## Docs

- [Architecture](docs/ARCHITECTURE.md): how a check flows through the system
- [API](docs/API.md): endpoints, including the admin review queue
- [Decisions](docs/DECISIONS.md): why things are built this way
- [ML model](backend/ml/README.md): training and retraining

## Reviewing reports (admin)

```bash
curl -H "Authorization: Bearer $ADMIN_TOKEN" https://YOUR-API/v1/admin/reports
curl -X POST -H "Authorization: Bearer $ADMIN_TOKEN" https://YOUR-API/v1/admin/reports/12/confirm
```

Confirming a report adds its domains to the block list, so every later check of those domains is Dangerous.
Shared domains (bit.ly, google.com, .gov.ng, and similar) are never blocked wholesale.
