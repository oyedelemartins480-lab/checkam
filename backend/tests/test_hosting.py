"""Behaviour on hosts with a temporary disk (Vercel)."""
import pytest
from fastapi.testclient import TestClient

from app import main
from app.config import Settings


def make(**kw):
    return Settings(_env_file=None, **kw)


def test_supabase_connection_strings_work_as_pasted():
    for start in ("postgres://", "postgresql://"):
        s = make(database_url=start + "u:p@h:6543/postgres", temporary_disk=True)
        assert s.database_url == "postgresql+psycopg://u:p@h:6543/postgres"
        assert s.keeps_data


def test_temporary_disk_is_not_treated_as_storage():
    s = make(database_url="sqlite:///./checkam.db", temporary_disk=True)
    assert s.database_url == "sqlite:////tmp/checkam.db" and not s.keeps_data
    assert make(database_url="sqlite:///./checkam.db", temporary_disk=False).keeps_data


def test_default_salt_is_never_used():
    assert make(hash_salt="change-me-too").hash_salt != "change-me-too"
    assert make(hash_salt="mine").hash_salt == "mine"


@pytest.mark.parametrize("method,path,body", [
    ("post", "/v1/report", {"content": "http://bad.top/x"}),
    ("post", "/v1/appeal", {"domain": "a.com.ng", "contact": "a@a.ng", "message": "Please review my shop"}),
    ("get", "/v1/trends", None),
])
def test_nothing_is_accepted_that_would_be_lost(monkeypatch, method, path, body):
    monkeypatch.setattr(main, "settings", make(database_url="", temporary_disk=True))
    with TestClient(main.app) as c:
        r = c.request(method, path, json=body)
        assert r.status_code == 503 and "isn't open yet" in r.json()["detail"]
        assert c.post("/v1/check", json={"input": "http://gtbank-bvn-update.top/login.php"}).json()["verdict"] == "dangerous"
