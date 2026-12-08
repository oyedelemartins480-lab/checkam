"""Saved verdicts: repeat links reuse answers, dangerous websites flag new links instantly,
answers expire, reports force a fresh check, and nothing private is stored."""
import asyncio
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import db
from app.engine import store as store_mod
from app.engine.store import MemoryStore
from app.engine.verdict import check
from app.main import app

ADMIN = {"Authorization": "Bearer test-admin"}
KEY = {"X-API-Key": "test-key"}


def run(text, store):
    return asyncio.run(check(text, "en", store=store))


# ---------- engine level (in-memory store) ----------

def test_repeat_link_reuses_saved_answer():
    s = MemoryStore()
    first = run("http://gtbank-bvn-update.top/login.php", s)
    second = run("http://gtbank-bvn-update.top/login.php", s)
    assert first.links[0]["saved"] is None
    assert second.links[0]["saved"] == "link"
    assert second.verdict == first.verdict == "dangerous"
    assert second.links[0]["times_checked"] == 2


def test_new_link_on_dangerous_website_is_flagged_instantly():
    s = MemoryStore()
    run("http://gtbank-bvn-update.top/u/83jd92", s)
    other = run("http://gtbank-bvn-update.top/u/x71kq0", s)
    assert other.verdict == "dangerous"
    assert other.links[0]["saved"] == "website"
    assert other.links[0]["website_times_checked"] == 2


def test_one_bad_page_on_shared_hosting_does_not_flag_neighbours():
    s = MemoryStore()
    assert run("https://accessbank-secure.vercel.app/verify", s).verdict == "dangerous"
    neighbour = run("https://tolu-portfolio.vercel.app/", s)
    assert neighbour.links[0]["saved"] is None
    assert neighbour.verdict != "dangerous"


def test_page_level_evidence_does_not_condemn_whole_website():
    # The .apk path makes this link dangerous, but the website name itself is unremarkable.
    s = MemoryStore()
    assert run("https://downloads-hub.com/files/score.apk", s).verdict == "dangerous"
    other = run("https://downloads-hub.com/about", s)
    assert other.links[0]["saved"] is None


def test_safe_answers_expire_after_three_days(monkeypatch):
    s = MemoryStore()
    run("https://kuda.com/login", s)
    assert run("https://kuda.com/login", s).links[0]["saved"] == "link"
    real_now = store_mod.now
    monkeypatch.setattr(store_mod, "now", lambda: real_now() + timedelta(days=3, minutes=1))
    assert run("https://kuda.com/login", s).links[0]["saved"] is None


def test_dangerous_answers_last_thirty_days(monkeypatch):
    s = MemoryStore()
    run("http://gtbank-bvn-update.top/login.php", s)
    real_now = store_mod.now
    monkeypatch.setattr(store_mod, "now", lambda: real_now() + timedelta(days=29))
    assert run("http://gtbank-bvn-update.top/login.php", s).links[0]["saved"] == "link"


# ---------- API level (database store) ----------

@pytest.fixture()
def c():
    with TestClient(app) as client:
        yield client


def post(c, text):
    r = c.post("/v1/check", json={"input": text})
    assert r.status_code == 200, r.text
    return r.json()


def test_api_counts_and_reuse_survive_across_requests(c):
    url = "https://fidelity-bank-relief-portal.top/apply"
    a, b = post(c, url), post(c, url)
    assert a["links"][0]["saved"] is None and b["links"][0]["saved"] == "link"
    assert b["links"][0]["times_checked"] == a["links"][0]["times_checked"] + 1
    assert b["links"][0]["website_first_checked"]


def test_api_report_forces_fresh_check_but_keeps_counts(c):
    url = "https://sterling-loan-fast.xyz/start"
    post(c, url)
    before = post(c, url)
    assert before["links"][0]["saved"] == "link"
    c.post("/v1/report", json={"content": url})
    after = post(c, url)
    assert after["links"][0]["saved"] is None
    assert after["links"][0]["times_checked"] == before["links"][0]["times_checked"] + 1


def test_api_confirmed_report_overrides_saved_safe_answer(c):
    url = "https://ade-shoes-lagos.com.ng/order"
    assert post(c, url)["verdict"] == "safe"
    assert post(c, url)["links"][0]["saved"] == "link"
    rep = c.post("/v1/report", json={"content": url}).json()
    c.post(f"/v1/admin/reports/{rep['id']}/confirm", headers=ADMIN)
    now_bad = post(c, url)
    assert now_bad["verdict"] == "dangerous" and now_bad["risk_score"] == 100


def test_api_never_stores_query_strings(c):
    post(c, "https://first-bank-verify.top/login?phone=08031234567&acct=0123456789")
    with db._SessionLocal() as s:
        rows = s.scalars(select(db.SavedLinkVerdict)).all() + s.scalars(select(db.SavedWebsite)).all()
        blob = " ".join(str(getattr(r, "record", "")) + str(getattr(r, "domain", "")) for r in rows)
        logs = " ".join(str(l.url_hash) + str(l.domain) for l in s.scalars(select(db.CheckLog)).all())
    assert "08031234567" not in blob + logs
    assert "0123456789" not in blob + logs


def test_api_simultaneous_first_checks_of_one_link_all_succeed_and_count_exactly():
    """Regression test: 50 people checking the same brand-new link at the same instant must all get an
    answer, and the counter must be exact (atomic upserts, no lost updates, no duplicate-key errors)."""
    import httpx

    async def go():
        with TestClient(app):  # runs startup (DB + HTTP client)
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
                url = "https://race-condition-check.xyz/claim"
                rs = await asyncio.gather(*(client.post("/v1/check", json={"input": url}, headers=KEY) for _ in range(50)))
                assert all(r.status_code == 200 for r in rs), [r.status_code for r in rs]
                last = await client.post("/v1/check", json={"input": url}, headers=KEY)
                return last.json()["links"][0]["times_checked"]

    assert asyncio.run(go()) == 51
