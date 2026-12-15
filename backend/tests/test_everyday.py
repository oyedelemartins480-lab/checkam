"""Everyday messages and small websites people will really paste, and scams that must not slip through."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

SAFE = [
    "https://wmars.live", "https://lagosfoodie.shop", "https://techfest.online", "https://chowdeck.com",
    "https://mama-put-kitchen.com.ng/menu",
    "Your GTBank OTP is 445566. Do not share it with anyone.",
    "Your verification code is 8841. Never share your PIN or OTP with anyone, including bank staff.",
    "Debit Alert! Acct: 012****345 Amt: NGN5,000.00 Desc: POS Bal: NGN12,300",
    "Please submit your NIN slip to the faculty office before Friday.",
    "Mum I have reached school, I will call you later",
]
FLAGGED = [
    "Submit your ATM card number and PIN to receive your NELFUND payment",
    "Reply with your OTP to complete the transfer",
    "Do not share your OTP with anyone except our agent who will call you now",
    "Never share your password. To keep your account active, send your PIN and OTP now",
    "Do not ignore this message, send your BVN today",
    "Your ATM card has been blocked due to BVN. Call 08012345678 now to unblock",
    "http://opay-verification.com/login", "https://mtn-promo-ng.xyz",
]


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def verdict(c, text):
    r = c.post("/v1/check", json={"input": text}, headers={"X-API-Key": "test-key"})
    assert r.status_code == 200, r.text
    return r.json()["verdict"]


@pytest.mark.parametrize("text", SAFE)
def test_everyday_things_are_not_flagged(client, text):
    assert verdict(client, text) == "safe"


@pytest.mark.parametrize("text", FLAGGED)
def test_scams_are_flagged(client, text):
    assert verdict(client, text) in ("suspicious", "dangerous")
