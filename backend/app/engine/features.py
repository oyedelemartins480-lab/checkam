"""URL feature extraction for the ML model (layer 3).

Uses only the URL text (no network), so training and live prediction see exactly the
same inputs. Keep FEATURE_NAMES in sync with `url_features` - the training script and
the saved model both depend on the order."""
import math
import re
from collections import Counter

from . import data
from .urls import ParsedUrl

SUSPICIOUS_WORDS = (
    "verify", "verification", "update", "login", "signin", "secure", "account", "confirm",
    "bvn", "nin", "grant", "claim", "reward", "bonus", "unlock", "suspend", "suspended",
    "restore", "validate", "wallet", "free", "promo", "gift", "loan", "payout", "relief",
    "palliative", "support", "helpdesk", "customer-care", "reactivate", "token", "otp",
)

FEATURE_NAMES = [
    "url_len", "host_len", "path_len", "query_len", "dots_in_host", "hyphens_in_host",
    "digit_ratio_host", "subdomain_count", "is_ip", "has_at", "is_https", "risky_tld",
    "punycode", "brand_lookalike", "suspicious_words", "host_entropy", "path_depth",
    "special_chars", "ng_suffix", "is_shortener", "apk_download", "trusted_suffix",
]


def _entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = Counter(s)
    n = len(s)
    return -sum(c / n * math.log2(c / n) for c in counts.values())


def brand_lookalike(p: ParsedUrl) -> data.Brand | None:
    """A brand name appears in the hostname but the domain isn't that brand's official one."""
    d = data.load()
    if p.registered_domain in d.official_domains:
        return None
    if p.is_ip:
        return None
    name_part = ".".join(x for x in (p.subdomain, p.domain) if x).lower().replace("0", "o")
    labels = {lbl for lbl in re.split(r"[.\-_]", name_part) if lbl}
    joined = re.sub(r"[^a-z0-9]", "", name_part)
    for brand in d.brands:
        for kw in brand.keywords:
            k = kw.replace("-", "").replace("0", "o")
            # Short names (uba, mtn, glo, cbn, nin, bvn) must be a whole label, so "global" != "glo".
            if (len(k) <= 4 and k in labels) or (len(k) > 4 and k in joined):
                return brand
    return None


def url_features(p: ParsedUrl) -> list[float]:
    d = data.load()
    host = p.host_raw
    full = p.url.lower()
    digits = sum(ch.isdigit() for ch in host)
    words = sum(1 for w in SUSPICIOUS_WORDS if w in full)
    return [
        len(p.url),
        len(host),
        len(p.path),
        len(p.query),
        host.count("."),
        host.count("-"),
        digits / max(len(host), 1),
        len([s for s in p.subdomain.split(".") if s and s != "www"]),
        float(p.is_ip),
        float("@" in p.url.split("//", 1)[-1].split("/")[0]),
        float(p.scheme == "https"),
        float(p.tld in d.risky_tlds),
        float("xn--" in host),
        float(brand_lookalike(p) is not None),
        float(words),
        _entropy(p.domain),
        float(len([s for s in p.path.split("/") if s])),
        float(sum(full.count(c) for c in "~%=&_")),
        float(p.suffix.endswith("ng")),
        float(p.registered_domain in d.shorteners),
        float(p.path.lower().endswith(".apk")),
        float(p.suffix in data.TRUSTED_SUFFIXES),
    ]
