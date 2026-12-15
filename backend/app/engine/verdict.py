"""The verdict engine: runs the four layers and merges them into one answer.

Merge rules
  - A threat-list hit (layer 1) = Dangerous, full stop.
  - Allow-listed or .gov.ng/.edu.ng destinations = Safe (unless a list hit).
  - Otherwise heuristic, page and ML signals are combined (noisy-OR) into a 0-100 risk score.
    ML alone is capped so it can only ever make a link Suspicious.
  - Messages: link risk and scam-language risk are combined the same way.
  - The AI explainer (layer 4) writes the explanation but never changes the verdict.
"""
import asyncio
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

import httpx

from . import data, explainer, heuristics, language, lists, ml, network
from .store import (DOMAIN_SCOPE, WEBSITE_BAR, MemoryStore, SavedDomain, SavedLink, VerdictStore, domain_key,
                    is_shared_or_trusted, url_key)
from .features import brand_lookalike
from .signals import Signal, combine
from .urls import ParsedUrl, extract_urls, parse

DANGEROUS_AT = 70
SUSPICIOUS_AT = 35

# True of plenty of honest small websites, so they don't count as evidence that backs up the model.
WEAK_CONTEXT = {"risky_tld", "new_domain", "young_domain", "hyphens"}

SCAM_TYPE_LABELS = {
    "en": {
        "bank_impersonation": "Fake bank or fintech", "bvn_nin": "BVN / NIN / OTP theft",
        "govt_grant": "Fake government grant", "govt_impersonation": "Fake government agency",
        "giveaway": "Fake giveaway or promo", "loan": "Fake loan offer", "job": "Fake job or upfront fee",
        "investment": "Investment / Ponzi scam", "malware_apk": "Fake app (malware)",
        "brand_impersonation": "Fake brand page", "generic_phishing": "Phishing page", "unknown": "No scam type",
    },
    "pcm": {
        "bank_impersonation": "Fake bank or fintech", "bvn_nin": "Dem wan steal BVN / NIN / OTP",
        "govt_grant": "Fake government grant", "govt_impersonation": "Fake government agency",
        "giveaway": "Fake giveaway or promo", "loan": "Fake loan", "job": "Fake work or fee-first",
        "investment": "Investment / Ponzi wahala", "malware_apk": "Fake app (virus)",
        "brand_impersonation": "Fake brand page", "generic_phishing": "Phishing page", "unknown": "No scam type",
    },
}

def level(score: float) -> str:
    if score >= DANGEROUS_AT:
        return "dangerous"
    if score >= SUSPICIOUS_AT:
        return "suspicious"
    return "safe"


@dataclass
class LinkResult:
    input: str
    url: str
    final_url: str
    domain: str
    verdict: str
    score: float
    scam_type: str
    brand: str | None
    domain_age_days: int | None
    redirects: int
    page_title: str
    signals: list[Signal] = field(default_factory=list)
    saved: str | None = None          # None = checked fresh; "link" / "website" = saved answer reused
    times_checked: int = 0            # checks of this exact link on Checkam
    website_times_checked: int = 0    # checks of any link on this website
    website_first_checked: str | None = None


def _trusted(p: ParsedUrl) -> bool:
    d = data.load()
    return p.registered_domain in d.allowlist or p.suffix in data.TRUSTED_SUFFIXES


def _pick_scam_type(signals: list[Signal], verdict: str) -> str:
    if verdict == "safe":
        return "unknown"
    ordered = sorted((s for s in signals if s.scam_type), key=lambda s: -s.weight)
    if any(s.scam_type == "malware_apk" for s in ordered):
        return "malware_apk"
    return ordered[0].scam_type if ordered else "generic_phishing"


def _strip_query(url: str) -> str:
    return url.split("?", 1)[0].split("#", 1)[0]


def _from_saved(raw: str, p: ParsedUrl, saved: SavedLink, how: str) -> LinkResult:
    return LinkResult(
        input=raw, url=p.url, final_url=saved.final_url, domain=saved.domain, verdict=saved.verdict,
        score=saved.score, scam_type=saved.scam_type, brand=saved.brand, domain_age_days=saved.domain_age_days,
        redirects=saved.redirects, page_title=saved.page_title, signals=saved.signal_objects(), saved=how,
    )


def _save(store: VerdictStore, p: ParsedUrl, final: ParsedUrl, result: LinkResult) -> None:
    store.save_link(url_key(p), SavedLink(
        domain=result.domain, final_url=_strip_query(result.final_url), verdict=result.verdict,
        score=result.score, scam_type=result.scam_type, brand=result.brand,
        domain_age_days=result.domain_age_days, redirects=result.redirects, page_title=result.page_title,
        signals=[asdict(s) for s in result.signals],
        checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    ))
    # Mark the whole website dangerous only when the website itself carries the evidence.
    if result.verdict == "dangerous" and not is_shared_or_trusted(final):
        site = [s for s in result.signals if s.code in DOMAIN_SCOPE]
        site_score = 100.0 if any(s.code == "local_list" for s in site) else combine([s.weight for s in site])
        if site_score >= WEBSITE_BAR:
            store.save_domain(domain_key(final), SavedDomain(
                verdict="dangerous", scam_type=result.scam_type, brand=result.brand,
                signals=[asdict(s) for s in site],
                checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ))


def _with_counts(store: VerdictStore, p: ParsedUrl, result: LinkResult) -> LinkResult:
    counts = store.record_check(url_key(p), domain_key(parse(result.final_url)))
    result.times_checked = counts.link
    result.website_times_checked = counts.domain
    result.website_first_checked = counts.domain_since
    return result


async def check_link(client: httpx.AsyncClient, raw: str, db_blocked: set[str],
                     store: VerdictStore | None = None) -> LinkResult:
    store = store if store is not None else _default_store
    p = parse(raw)
    hit = lists.local_hit(p, db_blocked)   # always fresh: a newly confirmed scam overrides any saved answer

    # 1. Same link checked before?
    saved = store.get_link(url_key(p))
    if saved and not (hit and saved.verdict != "dangerous"):
        return _with_counts(store, p, _from_saved(raw, p, saved, "link"))

    # 2. A different link on a website already proven dangerous? Reuse the website's evidence and
    #    add this link's own warning signs - no network lookups or model needed.
    site = None if is_shared_or_trusted(p) else store.get_domain(domain_key(p))
    if site and not hit:
        signals = site.signal_objects()
        seen = {s.code for s in signals}
        signals += [s for s in heuristics.url_signals(p) if s.code not in seen]
        score = max(combine([s.weight for s in signals]), DANGEROUS_AT)
        result = LinkResult(
            input=raw, url=p.url, final_url=p.url, domain=p.registered_domain, verdict="dangerous", score=score,
            scam_type=site.scam_type if site.scam_type != "unknown" else _pick_scam_type(signals, "dangerous"),
            brand=site.brand, domain_age_days=None, redirects=0, page_title="", signals=signals, saved="website",
        )
        _save(store, p, p, result)
        return _with_counts(store, p, result)

    # 3. Never seen: full check.
    signals: list[Signal] = []

    # Run the slow, independent lookups at the same time.
    sb_task = lists.safe_browsing_hit(client, p.url)
    page_task = network.inspect(client, p.url)
    sb, page = await asyncio.gather(sb_task, page_task)

    final = parse(page.final_url) if page.final_url != p.url else p
    if final is not p and not hit:
        hit = lists.local_hit(final, db_blocked)
    hit = hit or sb
    age = None if (final.is_ip or _trusted(final)) else await network.domain_age_days(client, final.registered_domain)

    if hit:
        signals.append(hit)
        # Keep brand/type evidence so a list hit still gets a useful scam type and advice.
        signals += [s for s in heuristics.url_signals(final) if s.scam_type]
    else:
        signals += heuristics.url_signals(p)
        if (p.registered_domain in data.load().shorteners and not page.hops
                and final is p):
            signals.append(Signal("unexpanded_short", 20, "It's a short link, so you can't see where it really leads.",
                                  "Na short link, so you no fit see where e go really carry you.", "heuristics"))
        if final is not p:
            seen = {s.code for s in signals}
            signals += [s for s in heuristics.url_signals(final) if s.code not in seen]
            if (final.registered_domain != p.registered_domain
                    and p.registered_domain not in data.load().shorteners):
                signals.append(Signal("cross_redirect", 10, "It quietly redirects you to a different website.",
                                      "E dey carry you go another website quietly.", "page"))
        if age is not None:
            if age < 7:
                signals.append(Signal("new_domain", 45, "This website was created only a few days ago.",
                                      "Dem just create dis website few days ago.", "heuristics"))
            elif age < 30:
                signals.append(Signal("new_domain", 35, "This website is brand new (created in the last month).",
                                      "Dis website new well well (dem create am dis month).", "heuristics"))
            elif age < 180:
                signals.append(Signal("young_domain", 10, "This website is only a few months old.",
                                      "Dis website never reach one year.", "heuristics"))
        brand = brand_lookalike(final)
        if page.asks_for_secrets and not _trusted(final):
            signals.append(Signal("asks_secrets_page", 25 if brand else 15,
                                  "The page asks for passwords, PINs or card details.",
                                  "Di page dey ask for password, PIN or card details.", "page"))
        if page.title and not brand and not _trusted(final):
            title = page.title.lower().replace(" ", "")
            for b in data.load().brands:
                if any(len(k) > 4 and k.replace("-", "") in title for k in b.keywords):
                    signals.append(Signal("title_brand", 30, f"The page calls itself {b.name} but it isn't on {b.name}'s website.",
                                          f"Di page dey call itself {b.name} but e no dey {b.name} website.", "page",
                                          scam_type=heuristics._brand_scam_type(b), brand=b.name))
                    break
        prob = ml.probability(final)
        ml_sig = ml.ml_signal(prob)
        if ml_sig and not (ml.needs_support() and all(s.code in WEAK_CONTEXT for s in signals)):
            signals.append(ml_sig)

    if hit:
        score = 100.0
    elif _trusted(final) and not any(s.code == "apk_download" for s in signals):
        score, signals = 0.0, []
    else:
        score = combine([s.weight for s in signals])
    verdict = level(score)
    brand_name = next((s.brand for s in signals if s.brand), None)
    result = LinkResult(
        input=raw, url=p.url, final_url=final.url, domain=final.registered_domain, verdict=verdict,
        score=score, scam_type=_pick_scam_type(signals, verdict), brand=brand_name,
        domain_age_days=age, redirects=len(page.hops), page_title=page.title, signals=signals,
    )
    _save(store, p, final, result)
    return _with_counts(store, p, result)


# Used when no store is passed in (scripts, tests). The API passes a database-backed store.
_default_store: VerdictStore = MemoryStore()


@dataclass
class CheckResult:
    id: str
    mode: str                 # "link" | "message"
    verdict: str
    risk_score: float
    headline: str
    explanation: str
    explanation_source: str
    advice: str
    scam_type: str
    scam_type_label: str
    reasons: list[str]
    links: list[dict]
    checked_at: str
    lang: str

    def to_dict(self) -> dict:
        return asdict(self)


_LAYER_ORDER = {"lists": 0, "language": 1, "heuristics": 1, "page": 1, "ml": 2}


def _reasons(signals: list[Signal], lang: str, limit: int = 4) -> list[str]:
    """Most specific evidence first: list hits, then concrete warning signs, ML last."""
    out: list[str] = []
    for s in sorted(signals, key=lambda s: (_LAYER_ORDER.get(s.layer, 1), -s.weight)):
        r = s.reason(lang)
        if r not in out:
            out.append(r)
        if len(out) >= limit:
            break
    return out


async def check(text: str, lang: str = "en", db_blocked: set[str] | None = None,
                client: httpx.AsyncClient | None = None, store: VerdictStore | None = None) -> CheckResult:
    lang = lang if lang in ("en", "pcm") else "en"
    db_blocked = db_blocked or set()
    text = (text or "").strip()
    urls = extract_urls(text)
    is_link_only = len(urls) == 1 and len(text.split()) == 1
    own_client = client is None
    client = client or httpx.AsyncClient()
    try:
        link_results = await asyncio.gather(*(check_link(client, u, db_blocked, store) for u in urls))
        lang_signals = [] if is_link_only else language.message_signals(text)
        if lang_signals and urls:
            lang_signals.append(Signal("pressure_plus_link", 15,
                                       "It pressures you to click a link to fix or claim something.",
                                       "E dey push you make you click link to fix or collect something.", "language"))

        link_score = max((r.score for r in link_results), default=0.0)
        lang_score = combine([s.weight for s in lang_signals])
        if any(r.score >= 100 for r in link_results):
            score = 100.0
        else:
            score = combine([link_score, lang_score])
        verdict = level(score)

        all_signals = [s for r in link_results for s in r.signals] + lang_signals
        reasons = _reasons(all_signals, lang)
        scam_type = _pick_scam_type(all_signals, verdict)
        worst = max(link_results, key=lambda r: r.score, default=None)

        explanation, source = await explainer.explain(
            client, verdict=verdict, scam_type=scam_type, reasons=reasons, lang=lang,
            destination=worst.final_url if worst else None,
            page_title=worst.page_title if worst else None,
            message=None if is_link_only else text,
        )
    finally:
        if own_client:
            await client.aclose()

    return CheckResult(
        id=uuid.uuid4().hex[:12],
        mode="link" if is_link_only else "message",
        verdict=verdict,
        risk_score=score,
        headline=explainer.HEADLINES[lang][verdict],
        explanation=explanation,
        explanation_source=source,
        advice=explainer.ADVICE[lang][scam_type],
        scam_type=scam_type,
        scam_type_label=SCAM_TYPE_LABELS[lang][scam_type],
        reasons=reasons if verdict != "safe" else [],
        links=[{
            "url": r.url, "final_url": r.final_url, "domain": r.domain, "verdict": r.verdict,
            "redirects": r.redirects, "reasons": _reasons(r.signals, lang, 3) if r.verdict != "safe" else [],
            "saved": r.saved, "times_checked": r.times_checked,
            "website_times_checked": r.website_times_checked,
            "website_first_checked": r.website_first_checked,
        } for r in link_results],
        checked_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        lang=lang,
    )
