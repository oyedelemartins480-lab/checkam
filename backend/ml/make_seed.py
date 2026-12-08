"""Generates a SYNTHETIC starter dataset (ml/seed_urls.csv) so the model works out of the box.

It is built from patterns seen in Nigerian scams (lookalike bank names, cheap domain endings,
free hosting, IP addresses, .apk downloads) and from real legitimate sites. It is good enough
to bootstrap layer 3, but real data is much better - see ml/README.md for retraining with
PhishTank/OpenPhish/Kaggle data and your own confirmed reports.

    python -m ml.make_seed
"""
import csv
import random
from pathlib import Path

from app.engine import data

OUT = Path(__file__).resolve().parent / "seed_urls.csv"
rng = random.Random(42)

LEGIT_EXTRA = [
    "bbc.com", "cnn.com", "reddit.com", "stackoverflow.com", "medium.com", "spotify.com", "netflix.com",
    "zoom.us", "slack.com", "notion.so", "canva.com", "dropbox.com", "paypal.com", "binance.com",
    "coursera.org", "udemy.com", "w3schools.com", "bet9ja.com", "sportybet.com", "piggyvest.com",
    "cowrywise.com", "carbon.ng", "fairmoney.ng", "renmoney.com", "jiji.ng", "nairametrics.com",
    "legit.ng", "guardian.ng", "dailytrust.com", "businessday.ng", "pulse.ng", "bellanaija.com",
    "lagosstate.gov.ng", "firs.gov.ng", "ncc.gov.ng", "nnpcgroup.com", "dstv.com", "gotv.com",
    "bolt.eu", "uber.com", "glovo.com", "chowdeck.com", "jumia.com", "temu.com", "aliexpress.com",
    "shoprite.com.ng", "spar-nigeria.com", "mama-cass.com.ng", "chicken-republic.com", "kilimall.ng",
    "unilag-alumni.org", "covenantuniversity.edu.ng", "babcock.edu.ng", "pau.edu.ng", "techcabal.com",
]
LEGIT_PATHS = [
    "/", "/login", "/signin", "/personal", "/personal/accounts", "/business", "/about-us", "/contact",
    "/news/2025/11/latest-update", "/blog/how-to-save-money", "/careers", "/help", "/faq", "/products",
    "/watch?v=dQw4w9WgXcQ", "/p/12345", "/search?q=phones", "/en/support/account", "/privacy-policy",
    "/category/electronics", "/account/settings", "/promotions", "/apply", "/online-banking",
]
BAIT = ["verify", "update", "login", "secure", "account", "confirm", "bvn", "nin", "grant", "claim",
        "reward", "bonus", "unlock", "restore", "validate", "portal", "support", "helpdesk", "relief",
        "payout", "reactivate", "token", "promo", "free", "loan", "customer-care", "online"]
PHISH_PATHS = ["/", "/login.php", "/verify", "/update/bvn", "/secure/account", "/claim", "/index.html",
               "/form", "/auth/signin", "/nin-update.php", "/grant/apply", "/wallet/restore",
               "/?id=7781&ref=wa", "/otp", "/confirm-details", "/support/ticket"]
RISKY = sorted(data.load().risky_tlds - {"tk", "ml", "ga", "cf", "gq"}) + ["com", "net", "org", "info", "com.ng", "ng"]
FREE = ["vercel.app", "netlify.app", "web.app", "github.io", "weebly.com", "wixsite.com", "blogspot.com",
        "000webhostapp.com", "pages.dev", "onrender.com"]


# Real Nigerian small businesses often use dashes and place names - the model must not learn "dash = scam".
BIZ_A = ["ade", "tolu", "mama-ngozi", "chika", "emeka", "bisi", "funmi", "kunle", "zainab", "ibrahim", "grace",
         "royal", "golden", "prime", "unique", "divine", "blessed", "kings", "naija", "eko", "lekki", "yaba"]
BIZ_B = ["shoes", "fabrics", "cakes", "kitchen", "foods", "autos", "spare-parts", "pharmacy", "clinic", "hair",
         "beauty", "logistics", "realty", "properties", "printing", "gadgets", "phones", "laundry", "events",
         "catering", "tailoring", "school", "academy", "furniture", "electricals", "travels", "hotel"]
BIZ_C = ["", "", "-lagos", "-ng", "-abuja", "-ibadan", "-ph", "-ikeja", "-and-co", "-ventures", "-enterprises"]
BIZ_TLD = ["com.ng", "com.ng", "ng", "com", "com", "org.ng", "net"]
BIZ_PATHS = ["/", "/shop", "/order", "/about", "/contact", "/products/ankara-gown", "/menu", "/book",
             "/gallery", "/pricing", "/blog/opening-hours", "/cart", "/checkout", "/track?id=4471"]


def small_business() -> str:
    name = f"{rng.choice(BIZ_A)}-{rng.choice(BIZ_B)}{rng.choice(BIZ_C)}"
    return f"https://{rng.choice(['', 'www.'])}{name}.{rng.choice(BIZ_TLD)}{rng.choice(BIZ_PATHS)}"


def legit() -> list[str]:
    d = data.load()
    domains = sorted(d.allowlist | set(LEGIT_EXTRA))
    out = []
    for _ in range(2200):
        dom = rng.choice(domains)
        sub = rng.choice(["", "", "www.", "www.", "m.", "app.", "online.", "ibank.", "blog.", "help."])
        scheme = rng.choice(["https://", "https://", "https://", "http://"])
        out.append(f"{scheme}{sub}{dom}{rng.choice(LEGIT_PATHS)}")
    out += [small_business() for _ in range(1200)]
    return out


def phish() -> list[str]:
    d = data.load()
    kws = [k for b in d.brands for k in b.keywords]
    out = []
    for _ in range(2200):
        kw = rng.choice(kws)
        bait = rng.choice(BAIT)
        tld = rng.choice(RISKY)
        n = rng.randint(1, 999)
        pattern = rng.randint(0, 9)
        scheme = rng.choice(["https://", "http://", "http://"])
        path = rng.choice(PHISH_PATHS)
        if pattern == 0:
            url = f"{scheme}{kw}-{bait}.{tld}{path}"
        elif pattern == 1:
            url = f"{scheme}{bait}-{kw}{n}.{tld}{path}"
        elif pattern == 2:
            url = f"{scheme}{kw}.{bait}-portal.{tld}{path}"
        elif pattern == 3:
            url = f"http://{rng.randint(23, 223)}.{rng.randint(0, 255)}.{rng.randint(0, 255)}.{rng.randint(1, 254)}/{kw}{path}"
        elif pattern == 4:
            url = f"https://{kw}-{bait}{rng.choice(['', str(n)])}.{rng.choice(FREE)}{path}"
        elif pattern == 5:
            url = f"{scheme}{kw}.{bait}.{rng.choice(['secure', 'auth', 'ng', 'online'])}.{''.join(rng.choices('abcdefghijklmnopqrstuvwxyz', k=rng.randint(5, 10)))}.{tld}{path}"
        elif pattern == 6:
            url = f"{scheme}{''.join(rng.choices('abcdefghijklmnopqrstuvwxyz0123456789', k=rng.randint(6, 14)))}.{tld}/{kw}/{bait}{path}"
        elif pattern == 7:
            url = f"{scheme}{rng.choice(['get', 'free', 'my', 'new'])}-{rng.choice(['bet', 'score', 'update', 'bank', kw])}-app.{tld}/download/{kw}{rng.choice(['', '-v2', '-pro'])}.apk"
        elif pattern == 8:
            url = f"{scheme}{kw.replace('o', '0', 1) if 'o' in kw else kw + 'ng'}{rng.choice(['', '-ng', 'online'])}.{tld}{path}"
        else:
            url = f"{scheme}{rng.choice(['fg', 'cbn', 'nimc', 'mtn', 'dangote'])}-{rng.choice(['grant', 'relief', 'giveaway', 'empowerment', 'palliative', 'promo'])}-{rng.randint(2024, 2027)}.{tld}{path}"
        out.append(url)
    return out


def main() -> None:
    rows = [(u, 0) for u in legit()] + [(u, 1) for u in phish()]
    rng.shuffle(rows)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "label"])
        w.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
