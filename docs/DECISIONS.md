# Decisions

Short records of why things are the way they are. Add one whenever you change direction.

1. **Web app first, Android later.** A website works on every phone, including iPhones, and proves demand
   before the Play Store work. The PWA share target already gives Android users "Share → Checkam".
2. **Next.js + FastAPI.** Python keeps the ML model and the engine in one language. Next.js gives a fast,
   installable web app with free Vercel hosting. One API serves the web app and partners alike.
3. **Four layers, one merge.** Lists are certain, so a list hit wins. Rules are explainable. The ML model
   catches unseen links but is capped, so it can't cause hard blocks alone. The LLM only explains; it never
   decides, which keeps verdicts consistent and cheap.
4. **Noisy-OR scoring** instead of adding points: several weak signs add up, nothing passes 100, and
   adding a new rule doesn't require re-tuning the others.
5. **Vague user-facing reasons** ("brand-new website"), never exact thresholds ("< 7 days"), so scammers
   can't tune around the rules (security review).
6. **"Flagged as likely dangerous", never "this is a scam/scammer"**, plus an appeals flow (legal review).
7. **No score shown to users.** Three colours, one big sentence, a big "Go back" button and a small grey
   "Open anyway" (UX review for older and low-literacy users).
8. **Privacy by default.** No accounts, no stored messages, URLs hashed without query strings, salted IP
   hashes only for anti-abuse. Shared content reaches the app by POST and a 2-minute cookie, never in the URL.
9. **Brand names hidden on Trends** until banks have been warned (`TRENDS_SHOW_BRAND_NAMES`), per the bank
   fraud lead's advice. Sectors are shown instead.
10. **Server-side link visits** with a phone user-agent, public IPs only, no JavaScript, 200 KB cap and
    manual redirect checks. The user's device never touches the scam site, and SSRF is blocked.
11. **Synthetic seed model, clearly labelled.** It's useful on day one, but it must be retrained on real data
    before quoting accuracy. Never pitch made-up numbers.
12. **In-memory rate limiter** for one instance. Swap for Redis (Upstash) when running more than one.
13. **Typeface choice.** Atkinson Hyperlegible for body text was designed for low-vision readers, and its
    slashed zero makes "0pay" vs "opay" visible. Bricolage Grotesque for the big verdict words.
14. **Saved verdicts in the database, at two levels.** Repeat links get the saved answer in milliseconds,
    and once a website itself is proven dangerous, every new link on it is flagged instantly. That matters because
    scammers send each victim a unique link. Only the engine's own results are saved; users can't write verdicts.
15. **Answers expire by verdict:** dangerous after 30 days, suspicious after 1 day, safe after 3 days. A new report
    about a website wipes its saved answers. A confirmed scam list entry always overrides a saved "safe".
16. **Concurrency-safe writes.** Every save is an atomic upsert with in-database counter increments, committed
    immediately, and no database connection is held while a check waits on the network. Load test: 1,000
    simultaneous checks with no errors, and 100 simultaneous first checks of one new link counted exactly.
17. **"Checked N times" is the honest wording,** not "N people": one person can check twice.
