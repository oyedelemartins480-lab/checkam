"""Saved verdicts: so a link (or a whole scam website) is only fully checked once, and every
later check by anyone gets the saved answer instantly.

Two levels:
  - Link level: the exact link (privacy-hashed, without its query string). A repeat gets the saved answer.
  - Website level: once a website itself is proven dangerous (on a scam list, or the domain alone carries
    enough evidence - lookalike bank name, brand-new, risky ending...), every NEW link on that website is
    flagged instantly too. Scammers send each victim a unique link, so exact-link saving alone rarely repeats.

Answers expire, because websites change: dangerous 30 days, suspicious 1 day, safe 3 days. A new report
about a website wipes its saved answers so the next check is done fresh.

Nothing a user types ever becomes a saved verdict directly - only the engine's own results do.
"""
from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol

from . import data
from .heuristics import FREE_HOSTS
from .signals import Signal
from .urls import ParsedUrl

LINK_TTL = {
    "dangerous": timedelta(days=30),
    "suspicious": timedelta(days=1),
    "safe": timedelta(days=3),
}
DOMAIN_TTL = timedelta(days=30)

# Evidence that belongs to the website itself, not to one page on it. Only these can make a whole
# website "known dangerous".
DOMAIN_SCOPE = {
    "local_list", "brand_lookalike", "punycode", "ip_host", "new_domain", "risky_tld", "hyphens",
    "many_subdomains", "free_host", "bait_words_host",
}
# A website is remembered as dangerous when one of its pages was Dangerous AND the website's own
# evidence is at least this strong (or it's on a scam list).
WEBSITE_BAR = 50


def now() -> datetime:
    return datetime.now(timezone.utc)


def url_key(p: ParsedUrl) -> str:
    """Privacy-preserving key for one link: hash of scheme+host+path, no query string."""
    return hashlib.sha256(f"{p.scheme}://{p.host_raw}{p.path}".encode()).hexdigest()


def domain_key(p: ParsedUrl) -> str:
    """The 'website' a link belongs to. On shared hosting (x.vercel.app, x.blogspot.com) each
    subdomain is a different owner, so the full host is the website."""
    if any(p.host_raw == fh or p.host_raw.endswith("." + fh) for fh in FREE_HOSTS):
        return p.host_raw
    return p.registered_domain or p.host_raw


def is_shared_or_trusted(p: ParsedUrl) -> bool:
    d = data.load()
    return (p.registered_domain in d.allowlist or p.registered_domain in d.shorteners
            or p.suffix in data.TRUSTED_SUFFIXES)


@dataclass
class SavedLink:
    domain: str
    final_url: str            # stored without its query string
    verdict: str
    score: float
    scam_type: str
    brand: str | None
    domain_age_days: int | None
    redirects: int
    page_title: str
    signals: list[dict]
    checked_at: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, raw: str) -> "SavedLink":
        return cls(**json.loads(raw))

    def signal_objects(self) -> list[Signal]:
        return [Signal(**s) for s in self.signals]


@dataclass
class SavedDomain:
    verdict: str
    scam_type: str
    brand: str | None
    signals: list[dict]
    checked_at: str

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, raw: str) -> "SavedDomain":
        return cls(**json.loads(raw))

    def signal_objects(self) -> list[Signal]:
        return [Signal(**s) for s in self.signals]


@dataclass
class Counts:
    link: int
    domain: int
    domain_since: str | None  # ISO date the website was first checked


class VerdictStore(Protocol):
    def get_link(self, key: str) -> SavedLink | None: ...
    def get_domain(self, domain: str) -> SavedDomain | None: ...
    def save_link(self, key: str, saved: SavedLink) -> None: ...
    def save_domain(self, domain: str, saved: SavedDomain) -> None: ...
    def record_check(self, key: str, domain: str) -> Counts: ...
    def invalidate_domains(self, domains: set[str]) -> int: ...


class MemoryStore:
    """In-process store. Used by tests and as a fallback; the API uses DbStore."""

    def __init__(self) -> None:
        self._links: dict[str, tuple[datetime, SavedLink]] = {}
        self._domains: dict[str, tuple[datetime, SavedDomain]] = {}
        self._link_counts: dict[str, int] = {}
        self._domain_counts: dict[str, tuple[int, str]] = {}
        self._lock = threading.Lock()

    def get_link(self, key):
        item = self._links.get(key)
        return item[1] if item and item[0] > now() else None

    def get_domain(self, domain):
        item = self._domains.get(domain)
        return item[1] if item and item[0] > now() else None

    def save_link(self, key, saved):
        with self._lock:
            self._links[key] = (now() + LINK_TTL[saved.verdict], saved)

    def save_domain(self, domain, saved):
        with self._lock:
            self._domains[domain] = (now() + DOMAIN_TTL, saved)

    def record_check(self, key, domain):
        with self._lock:
            self._link_counts[key] = self._link_counts.get(key, 0) + 1
            n, since = self._domain_counts.get(domain, (0, now().date().isoformat()))
            self._domain_counts[domain] = (n + 1, since)
            return Counts(self._link_counts[key], n + 1, since)

    def invalidate_domains(self, domains):
        with self._lock:
            before = len(self._links) + len(self._domains)
            self._links = {k: v for k, v in self._links.items() if v[1].domain not in domains}
            self._domains = {k: v for k, v in self._domains.items() if k not in domains}
            return before - len(self._links) - len(self._domains)
