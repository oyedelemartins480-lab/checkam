"""Live lookups must never break a check, whatever a website or registry sends back."""
import asyncio
import socket

import httpx
import pytest

from app.config import get_settings
from app.engine import network


@pytest.fixture(autouse=True)
def online(monkeypatch):
    monkeypatch.setattr(get_settings(), "enable_network_checks", True)
    network._age_cache.clear()


def run(coro_fn, reply):
    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(lambda _: reply)) as c:
            return await coro_fn(c)
    return asyncio.run(go())


@pytest.mark.parametrize("error", [socket.gaierror(-2, "unknown"), OSError(16, "Device or resource busy")])
def test_website_that_does_not_exist(monkeypatch, error):
    def fail(*_):
        raise error
    monkeypatch.setattr(network.socket, "getaddrinfo", fail)
    info = run(lambda c: network.inspect(c, "http://gone.top/login"), httpx.Response(200))
    assert not info.fetched and info.error


@pytest.mark.parametrize("where", ["mailto:a@b.c", "http://[::bad", "http://a:99999999/", "intent://x"])
def test_strange_redirects(monkeypatch, where):
    async def public(_):
        return None
    monkeypatch.setattr(network, "_check_public", public)
    assert not run(lambda c: network.inspect(c, "http://a.top/x"), httpx.Response(302, headers={"location": where})).fetched


@pytest.mark.parametrize("body", [[], {"events": None}, {"events": [{"eventAction": "registration"}]},
                                  {"events": [{"eventAction": "registration", "eventDate": "soon"}]}])
def test_strange_registry_replies(body):
    assert run(lambda c: network.domain_age_days(c, "a.top"), httpx.Response(200, json=body)) is None


@pytest.mark.parametrize("when", ["2020-01-01", "2020-01-01T00:00:00", "2020-01-01T00:00:00Z"])
def test_registration_dates(when):
    body = {"events": [{"eventAction": "registration", "eventDate": when}]}
    assert run(lambda c: network.domain_age_days(c, "a.top"), httpx.Response(200, json=body)) > 365


def test_new_honest_website_is_at_most_suspicious(monkeypatch):
    """A days-old .shop site deserves caution, not a "dangerous" label."""
    from app.engine import verdict
    from app.engine.store import MemoryStore

    async def five_days(*_):
        return 5

    async def page(_, url):
        return network.PageInfo(final_url=url, fetched=True, title="Ada's Kitchen")
    monkeypatch.setattr(network, "domain_age_days", five_days)
    monkeypatch.setattr(network, "inspect", page)
    fresh = run(lambda c: verdict.check_link(c, "https://adaskitchen.shop", set(), MemoryStore()), httpx.Response(200))
    scam = run(lambda c: verdict.check_link(c, "https://gtbank-verify.shop/login", set(), MemoryStore()), httpx.Response(200))
    assert fresh.verdict == "suspicious" and scam.verdict == "dangerous"
