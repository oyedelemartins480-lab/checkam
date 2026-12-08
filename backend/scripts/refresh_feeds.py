"""Downloads free phishing feeds into app/data/feeds/ (layer 1). Run hourly with cron
or a scheduled job on your host:

    python -m scripts.refresh_feeds

Feeds:
  - OpenPhish community feed (free, no key)
  - URLhaus recent URLs (free, no key; mostly malware download links)
  - PhishTank (optional; set PHISHTANK_APP_KEY after registering at phishtank.org)
"""
import os
import sys
from pathlib import Path

import httpx

FEEDS_DIR = Path(__file__).resolve().parents[1] / "app" / "data" / "feeds"

FEEDS = {
    "openphish.txt": "https://openphish.com/feed.txt",
    "urlhaus.txt": "https://urlhaus.abuse.ch/downloads/text_recent/",
}


def main() -> int:
    FEEDS_DIR.mkdir(parents=True, exist_ok=True)
    key = os.getenv("PHISHTANK_APP_KEY")
    if key:
        FEEDS["phishtank.csv"] = f"https://data.phishtank.com/data/{key}/online-valid.csv"
    ok = 0
    with httpx.Client(timeout=30, headers={"User-Agent": "checkam-feed-refresh/1.0"}, follow_redirects=True) as c:
        for name, url in FEEDS.items():
            try:
                r = c.get(url)
                r.raise_for_status()
                text = r.text
                if name.endswith(".csv"):  # PhishTank CSV: url is the 2nd column
                    lines = [row.split(",")[1] for row in text.splitlines()[1:] if row.count(",") >= 2]
                    name, text = "phishtank.txt", "\n".join(lines)
                (FEEDS_DIR / name).write_text(text, encoding="utf-8")
                print(f"{name}: {len(text.splitlines())} entries")
                ok += 1
            except httpx.HTTPError as exc:
                print(f"{name}: failed ({exc})", file=sys.stderr)
    print("Restart the API (or call lists.reload_feeds()) to load new entries.")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
