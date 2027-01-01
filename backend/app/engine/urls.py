"""URL parsing helpers: extract links from messages, normalise them, split domains."""
import hashlib
import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import urlsplit, urlunsplit

import tldextract

# Use the bundled public-suffix snapshot; never download at runtime.
_extract = tldextract.TLDExtract(suffix_list_urls=())

# Matches http(s) links and bare domains like "gtbank-verify.xyz/login".
_URL_RE = re.compile(
    r"""(?xi)
    \b(
      (?:https?://|www\.)[^\s<>"'()]+
      |
      (?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,24}(?:/[^\s<>"'()]*)?
    )
    """
)
_TRAILING = ".,;:!?)]}'\""


@dataclass(frozen=True)
class ParsedUrl:
    url: str               # normalised full URL
    scheme: str
    host: str              # full hostname, lower-case, IDNA-decoded where possible
    host_raw: str          # as written (may contain punycode)
    subdomain: str
    domain: str            # e.g. "gtbank-verify"
    suffix: str            # e.g. "xyz" or "com.ng"
    registered_domain: str  # e.g. "gtbank-verify.xyz"
    path: str
    query: str
    is_ip: bool

    @property
    def tld(self) -> str:
        return self.suffix.rsplit(".", 1)[-1] if self.suffix else ""


def extract_urls(text: str, limit: int = 10) -> list[str]:
    """Find links in a pasted message. Bare domains only count if they have a known suffix."""
    found: list[str] = []
    text = text or ""
    for m in _URL_RE.finditer(text):
        candidate = m.group(1).rstrip(_TRAILING)
        if "@" in candidate.split("/")[0] or (m.start() > 0 and text[m.start() - 1] == "@"):
            continue  # email address, not a link
        if not candidate.lower().startswith(("http://", "https://", "www.")):
            ext = _extract(candidate.split("/")[0])
            if not ext.suffix:
                continue
        try:
            normalise(candidate)
        except ValueError:
            continue  # looks like a link but can't be one, e.g. "http://[abc/"
        if candidate not in found:
            found.append(candidate)
        if len(found) >= limit:
            break
    return found


def normalise(raw: str) -> str:
    raw = raw.strip()
    if not re.match(r"(?i)^[a-z][a-z0-9+.-]*://", raw):
        raw = "http://" + raw
    parts = urlsplit(raw)
    host = (parts.hostname or "").lower().rstrip(".")
    try:
        port = parts.port
    except ValueError:  # ":99999" or ":abc": drop it and still check the website
        port = None
    netloc = host + (f":{port}" if port else "")
    return urlunsplit((parts.scheme.lower(), netloc, parts.path or "/", parts.query, ""))


def parse(raw: str) -> ParsedUrl:
    url = normalise(raw)
    parts = urlsplit(url)
    host_raw = parts.hostname or ""
    try:
        host = host_raw.encode("ascii").decode("idna") if "xn--" in host_raw else host_raw
    except UnicodeError:
        host = host_raw
    is_ip = False
    try:
        ipaddress.ip_address(host_raw)
        is_ip = True
    except ValueError:
        pass
    ext = _extract(host_raw)
    registered = host_raw if is_ip else ".".join(p for p in (ext.domain, ext.suffix) if p)
    return ParsedUrl(
        url=url,
        scheme=parts.scheme,
        host=host,
        host_raw=host_raw,
        subdomain="" if is_ip else ext.subdomain,
        domain="" if is_ip else ext.domain,
        suffix="" if is_ip else ext.suffix,
        registered_domain=registered,
        path=parts.path,
        query=parts.query,
        is_ip=is_ip,
    )


def privacy_hash(p: ParsedUrl) -> str:
    """Hash of the URL without its query string (queries can hold tokens or phone numbers)."""
    base = f"{p.scheme}://{p.host_raw}{p.path}"
    return hashlib.sha256(base.encode()).hexdigest()
