"""Checkam API - FastAPI app and routes."""
import hashlib
import logging
from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import db
from .cache import RateLimiter
from .config import get_settings
from .engine import data, lists, ml
from .engine.urls import extract_urls, parse, privacy_hash
from .verdict_store import DbStore
from .engine.store import domain_key
from .engine.verdict import SCAM_TYPE_LABELS, check
from .schemas import (AppealRequest, CheckRequest, CheckResponse, ReportRequest, ReportResponse,
                      TrendItem, TrendsResponse)

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
settings = get_settings()
limiter = RateLimiter()
SECTOR_LABELS = {"bank": "Banks", "fintech": "Fintech apps", "government": "Government agencies",
                 "telco": "Telecoms", "brand": "Other brands"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    app.state.http = httpx.AsyncClient(headers={"Accept-Language": "en-NG,en;q=0.9"})
    yield
    await app.state.http.aclose()


app = FastAPI(
    title="Checkam API",
    version="1.0.0",
    description=("Check whether a link or message is a scam, built for Nigerian phone users. "
                 "Send a link or a whole SMS/WhatsApp message to `POST /v1/check`."),
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list,
                   allow_methods=["GET", "POST"], allow_headers=["*"])


# ---------- helpers ----------

def client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else "unknown")


def salted(value: str) -> str:
    return hashlib.sha256(f"{settings.hash_salt}:{value}".encode()).hexdigest()


def rate_limit(request: Request, x_api_key: str | None = Header(None)) -> str:
    """Anonymous traffic is limited per IP; API-key holders get a higher limit."""
    if x_api_key:
        if x_api_key not in settings.api_key_set:
            raise HTTPException(401, "Invalid API key.")
        key, limit, source = f"key:{x_api_key}", settings.key_rate_limit_per_minute, "api"
    else:
        key, limit, source = f"ip:{salted(client_ip(request))}", settings.anon_rate_limit_per_minute, "web"
    if not limiter.allow(key, limit):
        raise HTTPException(429, "Too many checks. Please wait a minute and try again.")
    return source


def needs_database() -> None:
    """Don't accept, or publish, anything that would be lost at the next restart."""
    if not settings.keeps_data:
        raise HTTPException(503, "This part of Checkam isn't open yet. Link and message checks work as normal. "
                                 f"Need help? Email {settings.contact_email}.")


def websites_in(text: str) -> set[str]:
    """Both the registered domain and the 'website' key for every link in a piece of text."""
    out = set()
    for u in extract_urls(text):
        p = parse(u)
        out |= {p.registered_domain, domain_key(p)}
    return {d for d in out if d}


def require_admin(authorization: str | None = Header(None)) -> None:
    if settings.admin_token == "change-me" or authorization != f"Bearer {settings.admin_token}":
        raise HTTPException(401, "Admin token required.")


# ---------- public routes ----------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/v1/meta")
def meta():
    """Which layers are switched on (no secrets)."""
    return {
        "layers": {
            "lists": {"local": True, "feeds": bool(lists._feed_entries()[0]),
                      "google_safe_browsing": bool(settings.google_safe_browsing_key)},
            "heuristics": True,
            "ml": ml.model_info(),
            "ai_explainer": bool(settings.openrouter_api_key),
            "network_checks": settings.enable_network_checks,
        },
        "reports_open": settings.keeps_data,
        "languages": ["en", "pcm"],
    }


@app.post("/v1/check", response_model=CheckResponse)
async def check_route(body: CheckRequest, request: Request, source: str = Depends(rate_limit),
                      session: Session = Depends(db.get_session)):
    if not extract_urls(body.input) and len(body.input.split()) < 3:
        raise HTTPException(422, "Paste a link, or a whole message that contains one.")
    blocked = db.blocked_domains(session)
    session.commit()  # release the DB connection before the (slow) network checks start
    result = await check(body.input, body.lang, blocked, request.app.state.http, store=DbStore(session))

    worst = max(result.links, key=lambda l: {"safe": 0, "suspicious": 1, "dangerous": 2}[l["verdict"]], default=None)
    parsed = parse(worst["final_url"]) if worst else None
    session.add(db.CheckLog(
        mode=result.mode, verdict=result.verdict, scam_type=result.scam_type,
        domain=parsed.registered_domain if parsed else None,
        # Shortener endings (bit.ly -> .ly) would mislead the Trends page, so they aren't counted.
        tld=parsed.tld if parsed and parsed.registered_domain not in data.load().shorteners else None,
        brand=_brand_from_reasons(parsed) if parsed and result.verdict != "safe" else None,
        url_hash=privacy_hash(parsed) if parsed else None, source=source,
    ))
    session.commit()
    return result.to_dict()


def _brand_from_reasons(p) -> str | None:
    from .engine.features import brand_lookalike
    b = brand_lookalike(p)
    return b.name if b else None


@app.post("/v1/report", response_model=ReportResponse, dependencies=[Depends(needs_database)])
def report(body: ReportRequest, request: Request, session: Session = Depends(db.get_session)):
    reporter = salted(client_ip(request))
    if not limiter.allow(f"report:{reporter}", 10):
        raise HTTPException(429, "You've sent a lot of reports. Please try again later.")
    r = db.Report(content=body.content.strip(), note=(body.note or "").strip() or None,
                  scam_type=body.scam_type, reporter=reporter)
    session.add(r)
    # A fresh report means the saved answer may be out of date: re-check these websites next time.
    DbStore(session).invalidate_domains(websites_in(r.content))
    session.commit()
    return ReportResponse(id=r.id, status="pending",
                          message="Thanks! A reviewer will check it. Confirmed scams protect everyone who checks after you.")


@app.post("/v1/appeal", dependencies=[Depends(needs_database)])
def appeal(body: AppealRequest, request: Request, session: Session = Depends(db.get_session)):
    if not limiter.allow(f"appeal:{salted(client_ip(request))}", 5):
        raise HTTPException(429, "Too many appeals. Please try again later.")
    a = db.Appeal(domain=body.domain.strip().lower(), contact=body.contact.strip(), message=body.message.strip())
    session.add(a)
    session.commit()
    return {"id": a.id, "status": "pending", "message": "Received. We review appeals within 48 hours."}


@app.get("/v1/trends", response_model=TrendsResponse, dependencies=[Depends(needs_database)])
def trends(days: int = Query(30, ge=1, le=365), session: Session = Depends(db.get_session)):
    """Aggregated counts only - no individual links, messages or numbers are ever published."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    logs = session.scalars(select(db.CheckLog).where(db.CheckLog.created_at >= since)).all()
    flagged = [l for l in logs if l.verdict != "safe"]
    confirmed = session.scalar(select(func.count()).select_from(db.Report)
                               .where(db.Report.status == "confirmed", db.Report.created_at >= since)) or 0

    by_type = Counter(l.scam_type for l in flagged)
    by_tld = Counter(l.tld for l in flagged if l.tld)
    brands = {b.name: b for b in data.load().brands}
    if settings.trends_show_brand_names:
        by_target = Counter(l.brand for l in flagged if l.brand)
        target_items = [TrendItem(key=k, label=k, count=v) for k, v in by_target.most_common(8)]
    else:
        by_target = Counter(brands[l.brand].sector for l in flagged if l.brand in brands)
        target_items = [TrendItem(key=k, label=SECTOR_LABELS.get(k, k), count=v) for k, v in by_target.most_common(8)]

    return TrendsResponse(
        period_days=days, total_checks=len(logs), flagged=len(flagged), confirmed_reports=confirmed,
        by_scam_type=[TrendItem(key=k, label=SCAM_TYPE_LABELS["en"].get(k, k), count=v)
                      for k, v in by_type.most_common()],
        by_target=target_items,
        top_tlds=[TrendItem(key=k, label=f".{k}", count=v) for k, v in by_tld.most_common(8)],
        note="Counts from checks and reports on Checkam. Individual links and messages are never published.",
    )


# ---------- admin routes (review queue) ----------

@app.get("/v1/admin/reports", dependencies=[Depends(require_admin)])
def list_reports(status: str = "pending", session: Session = Depends(db.get_session)):
    rows = session.scalars(select(db.Report).where(db.Report.status == status)
                           .order_by(db.Report.created_at.desc()).limit(200)).all()
    return [{"id": r.id, "created_at": r.created_at, "content": r.content, "note": r.note,
             "scam_type": r.scam_type, "status": r.status} for r in rows]


@app.post("/v1/admin/reports/{report_id}/{action}", dependencies=[Depends(require_admin)])
def review_report(report_id: int, action: str, session: Session = Depends(db.get_session)):
    if action not in ("confirm", "reject"):
        raise HTTPException(400, "Action must be 'confirm' or 'reject'.")
    r = session.get(db.Report, report_id)
    if not r:
        raise HTTPException(404, "Report not found.")
    r.status = "confirmed" if action == "confirm" else "rejected"
    added = []
    if action == "confirm":
        d = data.load()
        for u in extract_urls(r.content):
            p = parse(u)
            dom = p.registered_domain
            # Never block trusted or shared domains (shorteners, big platforms) wholesale.
            if dom in d.allowlist or dom in d.shorteners or p.suffix in data.TRUSTED_SUFFIXES:
                continue
            if not session.get(db.BlockedDomain, dom):
                session.add(db.BlockedDomain(domain=dom, source=f"report:{r.id}"))
                added.append(dom)
        DbStore(session).invalidate_domains(websites_in(r.content))
    session.commit()
    return {"id": r.id, "status": r.status, "blocked_domains_added": added}


@app.get("/v1/admin/appeals", dependencies=[Depends(require_admin)])
def list_appeals(session: Session = Depends(db.get_session)):
    rows = session.scalars(select(db.Appeal).where(db.Appeal.status == "pending")).all()
    return [{"id": a.id, "domain": a.domain, "contact": a.contact, "message": a.message,
             "created_at": a.created_at} for a in rows]


@app.post("/v1/admin/appeals/{appeal_id}/{action}", dependencies=[Depends(require_admin)])
def review_appeal(appeal_id: int, action: str, session: Session = Depends(db.get_session)):
    if action not in ("accept", "decline"):
        raise HTTPException(400, "Action must be 'accept' or 'decline'.")
    a = session.get(db.Appeal, appeal_id)
    if not a:
        raise HTTPException(404, "Appeal not found.")
    a.status = "accepted" if action == "accept" else "declined"
    if action == "accept":
        blocked = session.get(db.BlockedDomain, a.domain)
        if blocked:
            session.delete(blocked)
        DbStore(session).invalidate_domains({a.domain})
    session.commit()
    return {"id": a.id, "status": a.status,
            "note": "If the domain should never be flagged, also add it to app/data/allowlist.txt."}
