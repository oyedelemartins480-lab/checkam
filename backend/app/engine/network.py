"""Network lookups: expanding short links, following redirects, reading the page title,
and checking how old a domain is (RDAP).

Safety rules for fetching scam pages:
  - only http/https, only public IP addresses (blocks SSRF into internal networks)
  - redirects are followed manually, re-checking every hop (max 5)
  - short timeouts, response capped at 200 KB, no cookies, no JavaScript executed
  - a phone browser user-agent, because many scam pages only show themselves to phones
"""
import asyncio
import ipaddress
import logging
import re
import socket
from dataclasses import dataclass, field
from datetime import datetime, timezone
from urllib.parse import urljoin

import httpx

from ..config import get_settings

log = logging.getLogger(__name__)

MOBILE_UA = ("Mozilla/5.0 (Linux; Android 13; SM-A145F) AppleWebKit/537.36 "
             "(KHTML, like Gecko) Chrome/124.0 Mobile Safari/537.36")
MAX_BYTES = 200_000
MAX_HOPS = 5


@dataclass
class PageInfo:
    final_url: str
    hops: list[str] = field(default_factory=list)
    status: int | None = None
    title: str = ""
    asks_for_secrets: bool = False
    fetched: bool = False
    error: str | None = None


class BlockedAddress(Exception):
    pass


def _is_public(host: str) -> bool:
    try:
        infos = socket.getaddrinfo(host, None)
    except (OSError, UnicodeError):
        # Not only gaierror: Vercel reports names that don't exist as "OSError: Device or resource busy".
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        # not is_global also covers carrier-grade NAT (100.64.0.0/10), used by some cloud metadata services
        if not ip.is_global or ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_multicast or ip.is_unspecified:
            return False
    return True


async def _check_public(host: str) -> None:
    ok = await asyncio.to_thread(_is_public, host)
    if not ok:
        raise BlockedAddress(host)


_TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_SECRET_FIELD_RE = re.compile(
    r"<input[^>]+(type=[\"']?password|name=[\"']?[^\"'>]*(pin|bvn|otp|cvv|card|token)[^\"'>]*)", re.I)


async def inspect(client: httpx.AsyncClient, url: str) -> PageInfo:
    """Follow the link like a phone would and read basic facts about the page it lands on."""
    info = PageInfo(final_url=url)
    if not get_settings().enable_network_checks:
        return info
    current = url
    try:
        for _ in range(MAX_HOPS + 1):
            host = httpx.URL(current).host
            await _check_public(host)
            async with client.stream("GET", current, headers={"User-Agent": MOBILE_UA},
                                     follow_redirects=False,
                                     timeout=get_settings().fetch_timeout_seconds) as r:
                info.status = r.status_code
                if r.is_redirect and "location" in r.headers:
                    nxt = urljoin(current, r.headers["location"])
                    info.hops.append(nxt)
                    current = nxt
                    continue
                body = b""
                async for chunk in r.aiter_bytes():
                    body += chunk
                    if len(body) >= MAX_BYTES:
                        break
                html = body.decode(r.encoding or "utf-8", errors="ignore")
                m = _TITLE_RE.search(html)
                info.title = re.sub(r"\s+", " ", m.group(1)).strip()[:150] if m else ""
                info.asks_for_secrets = bool(_SECRET_FIELD_RE.search(html))
                info.fetched = True
                break
    except BlockedAddress as exc:
        info.error = f"blocked non-public address: {exc}"
    except (httpx.HTTPError, httpx.InvalidURL, LookupError, OSError, ValueError) as exc:
        info.error = type(exc).__name__
    info.final_url = current
    return info


_age_cache: dict[str, int | None] = {}


async def domain_age_days(client: httpx.AsyncClient, domain: str) -> int | None:
    """Days since the domain was registered, via the public RDAP bootstrap service."""
    if not get_settings().enable_network_checks or not domain or domain.replace(".", "").isdigit():
        return None
    if domain in _age_cache:
        return _age_cache[domain]
    age = None
    try:
        r = await client.get(f"https://rdap.org/domain/{domain}", timeout=3.0, follow_redirects=True)
        if r.status_code == 200:
            for ev in r.json().get("events") or []:
                if ev.get("eventAction") == "registration":
                    created = datetime.fromisoformat(ev["eventDate"].replace("Z", "+00:00"))
                    if created.tzinfo is None:
                        created = created.replace(tzinfo=timezone.utc)
                    age = (datetime.now(timezone.utc) - created).days
                    break
    except (httpx.HTTPError, httpx.InvalidURL, AttributeError, OSError, TypeError, ValueError, KeyError) as exc:
        log.info("RDAP lookup failed for %s: %s", domain, exc)
    if len(_age_cache) > 10_000:
        _age_cache.clear()
    _age_cache[domain] = age
    return age
