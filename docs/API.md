# API

Interactive reference: `GET /docs` (Swagger) on the running API.

| Method | Path | Auth | Purpose |
| --- | --- | --- | --- |
| POST | `/v1/check` | optional `X-API-Key` | Check a link or message. Body: `{"input": "...", "lang": "en" \| "pcm"}` |
| POST | `/v1/report` | none (10/min per IP) | Report a scam. Body: `{"content", "note"?, "scam_type"?}` |
| POST | `/v1/appeal` | none (5/min per IP) | Site owner asks for a review. Body: `{"domain", "contact", "message"}` |
| GET | `/v1/trends?days=30` | none | Aggregated counts by scam type, target sector and domain ending |
| GET | `/v1/meta` | none | Which layers are switched on, model version and metrics |
| GET | `/health` | none | Health check |
| GET | `/v1/admin/reports?status=pending` | `Authorization: Bearer ADMIN_TOKEN` | Review queue |
| POST | `/v1/admin/reports/{id}/confirm` or `/reject` | admin | Confirming blocks the report's domains |
| GET | `/v1/admin/appeals` | admin | Pending appeals |
| POST | `/v1/admin/appeals/{id}/accept` or `/decline` | admin | Accepting unblocks the domain |

## Rate limits

- **Anonymous:** 30 checks per minute per IP.
- **API key:** 120 per minute (`API_KEYS` env, comma separated).
- **Over the limit:** HTTP 429 with a plain-English message.

## Check response

| Field | Meaning |
| --- | --- |
| `verdict` | `safe` / `suspicious` / `dangerous` |
| `risk_score` | 0–100. For API clients only; the web app doesn't show numbers to users. |
| `headline`, `explanation`, `advice` | Ready-to-show text in the requested language |
| `explanation_source` | `ai` or `template` |
| `scam_type`, `scam_type_label` | e.g. `bank_impersonation` / "Fake bank or fintech" |
| `reasons` | Up to 4 user-facing warning signs. They never reveal exact thresholds. |
| `links[]` | Per-link result, including where it really goes (`final_url`) |
| `links[].saved` | `null` = checked fresh, `"link"` = saved answer for this exact link, `"website"` = website already known dangerous |
| `links[].times_checked`, `website_times_checked`, `website_first_checked` | How often this link and website have been checked on Checkam, and since when |
| `mode` | `link` for a single link, `message` otherwise |
