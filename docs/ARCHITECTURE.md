# Architecture

```
 Phone / browser                     Checkam API (FastAPI)                         Outside services
 ───────────────                     ─────────────────────                         ────────────────
 Next.js web app ──POST /v1/check──▶ rate limit (per IP / API key)
 (or partner app via API key)        │
 Android share menu ─▶ /share-target  ├─ extract links from the message
   (cookie hand-off, no URL)          │
                                      ├─ per link, in parallel ───────────────────▶ Google Safe Browsing
                                      │   1. lists: local + DB blocklist, feeds        RDAP (domain age)
                                      │   2. heuristics on the URL                     the link itself
                                      │   network: follow redirects, page title,       (phone user-agent,
                                      │            password/PIN fields, domain age     public IPs only)
                                      │   3. ML model (URL features)
                                      │
                                      ├─ message language rules (BVN/OTP asks, threats, grants...)
                                      ├─ merge → verdict + scam type
                                      ├─ 4. explainer ─────────────────────────────▶ OpenRouter LLM (optional)
                                      └─ log (domain + hashed URL only) → DB ──▶ /v1/trends
```

## Code map

| Path | Purpose |
| --- | --- |
| `backend/app/main.py` | Routes, rate limiting, API keys, admin review queue, trends |
| `backend/app/engine/verdict.py` | Orchestrates the layers and merges the result |
| `backend/app/engine/lists.py` | Layer 1: blocklists, feeds, Safe Browsing |
| `backend/app/engine/heuristics.py` | Layer 2: URL warning signs |
| `backend/app/engine/network.py` | Safe link following, page reading, domain age |
| `backend/app/engine/ml.py`, `features.py` | Layer 3: model loading and the 22 URL features |
| `backend/app/engine/language.py` | Scam-language rules for messages and call transcripts |
| `backend/app/engine/explainer.py` | Layer 4: AI or template explanation; headlines and advice (EN + Pidgin) |
| `backend/app/data/` | Brands, allow/block lists, risky TLDs, shorteners. Edit these as you learn. |
| `backend/ml/` | Seed data generator, training script, saved model |
| `frontend/components/Checker.tsx` | Input, language toggle, examples, share-target hand-off |
| `frontend/components/VerdictPanel.tsx` | Verdict screen: colour band, reasons, advice, actions |

## Saved verdicts

Every check first looks for a saved answer, so the same link or scam website is fully checked only once:

1. **Same link checked before** (the key is a hash of scheme, host and path, with no query string) and the answer
   hasn't expired: return it instantly. A confirmed scam-list hit still overrides a saved "safe".
2. **A different link on a website already proven dangerous:** reuse the website's evidence, add this link's
   own warning signs, and return Dangerous. No network lookups or model are needed.
3. **Otherwise:** run the full check and save the answer.

| Saved answer | Expires after |
| --- | --- |
| Dangerous link | 30 days |
| Suspicious link | 1 day |
| Safe link | 3 days |
| Dangerous website | 30 days |

- **What counts as a dangerous website:** a page on it was Dangerous **and** the website itself carries the
  evidence (on a scam list, or its name scores at least 50 on lookalike brand, new domain, risky ending, punycode,
  IP address, free hosting or bait words). Page-only evidence such as a single `.apk` file doesn't condemn a whole
  website.
- **Shared hosting:** on platforms like `x.vercel.app` or `x.blogspot.com`, each subdomain is treated as its
  own website.
- **Reports:** a new report wipes the saved answers for that website, so the next check is fresh.
- **Counters:** checks of each link and each website are counted, and the warning screen shows
  "This website has been checked N times since…".
- **Code:** rules and the in-memory store are in `app/engine/store.py`; the database store is in
  `app/verdict_store.py`.

## How the merge works

- **Threat-list hit:** Dangerous, risk 100. Nothing else can override it.
- **Allow-listed** (top sites, official brand domains) **or `.gov.ng` / `.edu.ng` / `.mil.ng`:** Safe.
- **Otherwise:** every signal has a weight from 0 to 100, and they're combined with a noisy-OR
  (`1 − Π(1 − wᵢ)`), so several weak signs add up but nothing exceeds 100.
  - The ML signal is capped at 60, so the model alone can only make something Suspicious.
- **Messages:** the riskiest link and the scam-language score are combined the same way.
- **Thresholds:** 70 and above is Dangerous; 35 to 69 is Suspicious; below 35 is Safe.
- **Scam type:** comes from the strongest signal that carries one. A `.apk` download always wins.

## Data the system keeps

| Table | Holds | Doesn't hold |
| --- | --- | --- |
| `check_logs` | domain, ending, impersonated brand, hashed URL (no query), verdict, type | messages, query strings, IPs |
| `reports` | the content the user chose to report, note, status, salted IP hash | raw IPs |
| `blocked_domains` | confirmed scam domains | |
| `appeals` | domain, contact, message | |
| `saved_link_verdicts` | link hash, domain, verdict, warning signs, expiry, check count | the link's query string |
| `saved_websites` | website, dangerous-website evidence, expiry, check count | |
