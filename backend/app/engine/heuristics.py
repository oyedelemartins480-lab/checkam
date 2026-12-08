"""Layer 2: rule-based warning signs found in the URL itself (no network needed)."""
import re

from . import data
from .features import SUSPICIOUS_WORDS, brand_lookalike
from .signals import Signal
from .urls import ParsedUrl

FREE_HOSTS = (
    "vercel.app", "netlify.app", "web.app", "firebaseapp.com", "github.io", "glitch.me",
    "weebly.com", "wixsite.com", "blogspot.com", "000webhostapp.com", "ngrok-free.app",
    "ngrok.io", "pages.dev", "workers.dev", "onrender.com", "herokuapp.com", "godaddysites.com",
    "square.site", "sites.google.com", "forms.gle", "replit.app",
)


def url_signals(p: ParsedUrl) -> list[Signal]:
    d = data.load()
    out: list[Signal] = []
    full = p.url.lower()

    if p.is_ip:
        out.append(Signal("ip_host", 35,
                          "The link uses a number address instead of a real website name.",
                          "Dis link dey use number address, no be correct website name.", "heuristics"))
    if "xn--" in p.host_raw:
        out.append(Signal("punycode", 40,
                          "The website name uses look-alike letters to copy a real name.",
                          "Di website name dey use letters wey resemble original one to deceive.", "heuristics"))
    if "@" in full.split("//", 1)[-1].split("/")[0]:
        out.append(Signal("at_sign", 30,
                          "The link hides its real destination.",
                          "Dis link dey hide where e dey really carry you go.", "heuristics"))
    if p.tld in d.risky_tlds:
        out.append(Signal("risky_tld", 20,
                          f"It uses a cheap web address ending (.{p.tld}) that scammers often use.",
                          f"E dey use cheap website ending (.{p.tld}) wey scammers like.", "heuristics"))

    brand = brand_lookalike(p)
    if brand:
        out.append(Signal("brand_lookalike", 45,
                          f"It pretends to be {brand.name}, but it is not {brand.name}'s official website.",
                          f"E dey pretend to be {brand.name}, but no be {brand.name} real website.",
                          "heuristics",
                          scam_type=_brand_scam_type(brand), brand=brand.name))
    elif p.registered_domain not in d.official_domains:
        path_words = re.sub(r"[^a-z0-9]", "", p.path.lower())
        for b in d.brands:
            if any(len(k) > 4 and k.replace("-", "") in path_words for k in b.keywords):
                out.append(Signal("brand_in_path", 15,
                                  f"It mentions {b.name} but sends you to a different website.",
                                  f"E mention {b.name} but na another website e go carry you go.",
                                  "heuristics", scam_type=_brand_scam_type(b), brand=b.name))
                break

    # Bait words in the website NAME are evidence about the whole website; in the path, only about this page.
    host_hits = [w for w in SUSPICIOUS_WORDS if w in p.host_raw]
    path_hits = [w for w in SUSPICIOUS_WORDS if w in p.path.lower() and w not in host_hits]
    hits = host_hits + path_hits
    if host_hits:
        out.append(Signal("bait_words_host", min(10 + 5 * len(host_hits), 25),
                          "The address uses words scammers use to rush you (like verify, update or claim).",
                          "Di address get words wey scammers dey use rush person (like verify, update, claim).",
                          "heuristics"))
    elif path_hits:
        out.append(Signal("bait_words", min(10 + 5 * len(path_hits), 25),
                          "The address uses words scammers use to rush you (like verify, update or claim).",
                          "Di address get words wey scammers dey use rush person (like verify, update, claim).",
                          "heuristics"))

    sub_parts = [s for s in p.subdomain.split(".") if s and s != "www"]
    if len(sub_parts) >= 3:
        out.append(Signal("many_subdomains", 15,
                          "The website name is unusually long and layered.",
                          "Di website name too long and e get too many parts.", "heuristics"))
    if p.domain.count("-") >= 2:
        out.append(Signal("hyphens", 10,
                          "The website name is stitched together with many dashes.",
                          "Di website name get plenty dash join together.", "heuristics"))

    if p.path.lower().endswith(".apk"):
        out.append(Signal("apk_download", 70,
                          "This link downloads an app file directly. Fake apps like this steal bank details and OTPs.",
                          "Dis link go download app file straight. Fake app like dis dey steal bank details and OTP.",
                          "heuristics", scam_type="malware_apk"))

    for fh in FREE_HOSTS:
        if p.host_raw.endswith("." + fh) or p.host_raw == fh:
            out.append(Signal("free_host", 15 if not brand else 25,
                              "It is hosted on a free website builder, which real banks and agencies don't use.",
                              "Na free website builder dem take build am; real bank no dey use am.", "heuristics"))
            break

    if p.scheme == "http" and (brand or hits):
        out.append(Signal("no_https", 10,
                          "The page is not secure (no padlock), yet it asks for sensitive things.",
                          "Di page no secure (no padlock), but e dey ask for important details.", "heuristics"))
    return out


def _brand_scam_type(brand: data.Brand) -> str:
    if brand.sector in ("bank", "fintech"):
        return "bank_impersonation"
    if brand.name in ("NIMC", "NIBSS / BVN"):
        return "bvn_nin"
    if brand.sector == "government":
        return "govt_impersonation"
    if brand.sector == "telco":
        return "giveaway"
    return "brand_impersonation"
