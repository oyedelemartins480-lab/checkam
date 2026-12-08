"""Layer 1: known-bad lists.

Sources, checked in order:
  1. Checkam's own Nigerian scam list (data/blocklist.txt + confirmed reports in the DB)
  2. Downloaded open feeds (OpenPhish, URLhaus, PhishTank) in data/feeds/, refreshed by
     scripts/refresh_feeds.py
  3. Google Safe Browsing API (if a key is configured)
"""
import logging
from functools import lru_cache
from pathlib import Path

import httpx

from ..config import get_settings
from . import data
from .signals import Signal
from .urls import ParsedUrl, normalise

log = logging.getLogger(__name__)
FEEDS_DIR = data.DATA_DIR / "feeds"

LIST_HIT = dict(
    weight=100,
    reason_en="This link is on a list of confirmed scam and phishing websites.",
    reason_pcm="Dis link dey for list of websites wey don confirm say na scam.",
    layer="lists",
)


@lru_cache
def _feed_entries() -> tuple[frozenset[str], frozenset[str]]:
    """Returns (exact URLs, hostnames) from downloaded feeds. Cached until restart/refresh."""
    urls, hosts = set(), set()
    if FEEDS_DIR.exists():
        for f in FEEDS_DIR.glob("*.txt"):
            for line in f.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    n = normalise(line)
                except ValueError:
                    continue
                urls.add(n)
                host = n.split("//", 1)[-1].split("/")[0]
                hosts.add(host)
    return frozenset(urls), frozenset(hosts)


def reload_feeds() -> None:
    _feed_entries.cache_clear()


def local_hit(p: ParsedUrl, db_blocked: set[str]) -> Signal | None:
    d = data.load()
    if p.registered_domain in d.blocklist or p.host_raw in d.blocklist \
            or p.registered_domain in db_blocked or p.host_raw in db_blocked:
        return Signal("local_list", scam_type=None, **LIST_HIT)
    urls, hosts = _feed_entries()
    # Host-level matches are skipped for shared platforms (one bad page != whole platform bad).
    shared = p.registered_domain in d.allowlist or p.registered_domain in d.shorteners
    if p.url in urls or (not shared and p.host_raw in hosts):
        return Signal("feed_list", scam_type=None, **LIST_HIT)
    return None


async def safe_browsing_hit(client: httpx.AsyncClient, url: str) -> Signal | None:
    key = get_settings().google_safe_browsing_key
    if not key:
        return None
    body = {
        "client": {"clientId": "checkam", "clientVersion": "1.0"},
        "threatInfo": {
            "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING", "UNWANTED_SOFTWARE", "POTENTIALLY_HARMFUL_APPLICATION"],
            "platformTypes": ["ANY_PLATFORM"],
            "threatEntryTypes": ["URL"],
            "threatEntries": [{"url": url}],
        },
    }
    try:
        r = await client.post(
            f"https://safebrowsing.googleapis.com/v4/threatMatches:find?key={key}", json=body, timeout=3.0
        )
        if r.status_code == 200 and r.json().get("matches"):
            return Signal("safe_browsing", scam_type=None, **LIST_HIT)
    except (httpx.HTTPError, ValueError) as exc:
        log.warning("Safe Browsing check failed: %s", exc)
    return None
