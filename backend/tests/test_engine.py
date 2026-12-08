import asyncio

import pytest

from app.engine.urls import extract_urls, parse
from app.engine.verdict import check


def run(text, lang="en"):
    return asyncio.run(check(text, lang))


@pytest.mark.parametrize("url", [
    "https://www.gtbank.com/personal",
    "https://www.google.com",
    "https://nimc.gov.ng",
    "https://unilag.edu.ng/news",
    "https://mystore-lagos.com.ng/shop",
    "https://lekki-apartments.com.ng/listing/12",
    "https://kuda.com/login",
])
def test_legit_links_are_safe(url):
    assert run(url).verdict == "safe"


@pytest.mark.parametrize("url,scam_type", [
    ("http://gtbank-bvn-update.top/login.php", "bank_impersonation"),
    ("https://accessbank-secure.vercel.app/verify", "bank_impersonation"),
    ("https://opay-reward2026.click/claim", "bank_impersonation"),
    ("https://get-livescore-app.xyz/download/score.apk", "malware_apk"),
])
def test_scam_links_are_dangerous(url, scam_type):
    r = run(url)
    assert r.verdict == "dangerous"
    assert r.scam_type == scam_type
    assert r.reasons


def test_blocklist_hit_is_always_dangerous():
    r = run("gtbank-verify-account.xyz")
    assert r.verdict == "dangerous" and r.risk_score == 100


def test_bvn_message_is_dangerous():
    r = run("Dear customer your BVN has been suspended. Click https://bvn-verify-ng.online/update "
            "within 24 hours or your account will be blocked")
    assert r.mode == "message"
    assert r.verdict == "dangerous"
    assert r.scam_type == "bvn_nin"


def test_otp_call_transcript_is_dangerous():
    r = run("Hi this is John from Access Bank customer care, kindly send me the OTP we sent to your phone")
    assert r.verdict == "dangerous"


def test_normal_message_is_safe():
    assert run("Hey are we still meeting at 4pm at the library?").verdict == "safe"


def test_pidgin_output():
    r = run("http://gtbank-bvn-update.top/login.php", lang="pcm")
    assert r.lang == "pcm"
    assert "STOP" in r.headline
    assert "Bank" in r.advice or "bank" in r.advice


def test_reasons_never_leak_thresholds():
    r = run("http://gtbank-bvn-update.top/login.php")
    text = " ".join(r.reasons + [r.explanation])
    assert "score" not in text.lower() and "days" not in text.lower()


def test_extract_urls_from_message():
    msg = "Click bit.ly/abc or https://example.xyz/login. Email me at a@b.com"
    assert extract_urls(msg) == ["bit.ly/abc", "https://example.xyz/login"]


def test_parse_handles_ip_and_suffix():
    assert parse("http://45.33.12.9/x").is_ip
    p = parse("https://shop.example.com.ng/x")
    assert p.registered_domain == "example.com.ng" and p.suffix == "com.ng"
