# Checkam web app

Next.js (App Router) + Tailwind CSS v4. See the [main README](../README.md) for the full project.

```bash
npm install
cp .env.example .env.local   # set NEXT_PUBLIC_API_URL
npm run dev                  # http://localhost:3000
```

| Page | File |
| --- | --- |
| Checker + verdict | `app/page.tsx`, `components/Checker.tsx`, `components/VerdictPanel.tsx` |
| Report a scam | `app/report/` |
| Scam trends | `app/trends/` |
| API docs for partners | `app/developers/page.tsx` |
| Site wrongly flagged | `app/appeal/` |
| Privacy, Terms | `app/privacy/`, `app/terms/` |
| Android share target | `app/manifest.ts` + `app/share-target/route.ts` |
| Offline page / install | `public/sw.js` |

Design tokens (colours, fonts) live in `app/globals.css`.
