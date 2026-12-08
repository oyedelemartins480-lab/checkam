"""Loads the static data files (brands, allow/block lists, risky TLDs, shorteners) once."""
import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

# Restricted Nigerian suffixes: only real institutions can register these.
TRUSTED_SUFFIXES = ("gov.ng", "edu.ng", "mil.ng")


@dataclass(frozen=True)
class Brand:
    name: str
    sector: str
    keywords: tuple[str, ...]
    domains: tuple[str, ...]


@dataclass
class StaticData:
    brands: list[Brand]
    allowlist: set[str]
    blocklist: set[str]
    risky_tlds: set[str]
    shorteners: set[str]
    official_domains: dict[str, Brand] = field(default_factory=dict)


def _read_lines(name: str) -> set[str]:
    path = DATA_DIR / name
    out = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip().lower()
        if line and not line.startswith("#"):
            out.add(line)
    return out


@lru_cache
def load() -> StaticData:
    raw = json.loads((DATA_DIR / "brands.json").read_text(encoding="utf-8"))
    brands = [
        Brand(b["name"], b["sector"], tuple(k.lower() for k in b["keywords"]), tuple(d.lower() for d in b["domains"]))
        for b in raw["brands"]
    ]
    official = {d: b for b in brands for d in b.domains}
    allow = _read_lines("allowlist.txt") | set(official)
    return StaticData(
        brands=brands,
        allowlist=allow,
        blocklist=_read_lines("blocklist.txt"),
        risky_tlds=_read_lines("risky_tlds.txt"),
        shorteners=_read_lines("shorteners.txt"),
        official_domains=official,
    )
