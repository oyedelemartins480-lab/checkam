from fastapi.testclient import TestClient

from app.main import app

ADMIN = {"Authorization": "Bearer test-admin"}


def client():
    return TestClient(app)


def test_health():
    with client() as c:
        assert c.get("/health").json() == {"status": "ok"}


def test_check_link():
    with client() as c:
        r = c.post("/v1/check", json={"input": "http://gtbank-bvn-update.top/login.php"})
        assert r.status_code == 200
        body = r.json()
        assert body["verdict"] == "dangerous"
        assert body["mode"] == "link"
        assert body["links"][0]["domain"] == "gtbank-bvn-update.top"


def test_check_rejects_empty_input():
    with client() as c:
        assert c.post("/v1/check", json={"input": "hi"}).status_code == 422


def test_invalid_api_key():
    with client() as c:
        r = c.post("/v1/check", json={"input": "https://google.com"}, headers={"X-API-Key": "nope"})
        assert r.status_code == 401


def test_valid_api_key():
    with client() as c:
        r = c.post("/v1/check", json={"input": "https://google.com"}, headers={"X-API-Key": "test-key"})
        assert r.status_code == 200 and r.json()["verdict"] == "safe"


def test_report_confirm_blocks_domain():
    with client() as c:
        rep = c.post("/v1/report", json={"content": "Win N100k! https://mtn-free-data-promo.com/claim",
                                         "note": "WhatsApp broadcast"}).json()
        assert rep["status"] == "pending"
        assert c.get("/v1/admin/reports").status_code == 401
        pending = c.get("/v1/admin/reports", headers=ADMIN).json()
        assert any(p["id"] == rep["id"] for p in pending)
        done = c.post(f"/v1/admin/reports/{rep['id']}/confirm", headers=ADMIN).json()
        assert done["blocked_domains_added"] == ["mtn-free-data-promo.com"]
        r = c.post("/v1/check", json={"input": "https://mtn-free-data-promo.com/anything"}).json()
        assert r["verdict"] == "dangerous" and r["risk_score"] == 100


def test_confirm_never_blocks_shared_domains():
    with client() as c:
        rep = c.post("/v1/report", json={"content": "scam at https://bit.ly/x and https://www.google.com/a"}).json()
        done = c.post(f"/v1/admin/reports/{rep['id']}/confirm", headers=ADMIN).json()
        assert done["blocked_domains_added"] == []


def test_appeal_unblocks():
    with client() as c:
        rep = c.post("/v1/report", json={"content": "https://tolu-cakes-lagos.shop/order"}).json()
        c.post(f"/v1/admin/reports/{rep['id']}/confirm", headers=ADMIN)
        a = c.post("/v1/appeal", json={"domain": "tolu-cakes-lagos.shop", "contact": "tolu@example.com",
                                       "message": "This is my real cake business website."}).json()
        c.post(f"/v1/admin/appeals/{a['id']}/accept", headers=ADMIN)
        r = c.post("/v1/check", json={"input": "https://tolu-cakes-lagos.shop/order"}).json()
        assert r["risk_score"] < 100


def test_trends_hide_brand_names_by_default():
    with client() as c:
        c.post("/v1/check", json={"input": "http://gtbank-bvn-update.top/login.php"})
        t = c.get("/v1/trends?days=7").json()
        assert t["flagged"] >= 1
        assert all(item["label"] != "GTBank" for item in t["by_target"])
        assert any(item["label"] == "Banks" for item in t["by_target"])


def test_meta_has_no_secrets():
    with client() as c:
        m = c.get("/v1/meta").json()
        assert m["layers"]["ml"]["loaded"] is True
        assert "key" not in str(m).lower().replace("google_safe_browsing", "")
