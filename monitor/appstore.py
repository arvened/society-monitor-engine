"""Indirect people-side signal: daily App Store top-100 free apps per country.

Rises of VPN, mental-health/meditation, job-search, delivery or air-raid-alert apps say what people need now.
Source: Apple's public RSS feed generator (rss.marketingtools.apple.com), no key. We store facts only
(date, rank, app id, name, developer, genres), no icons or descriptions.
Output: DATA_DIR/appstore/YYYY-MM.csv  (day, country, rank, app_id, name, developer, genres)
Usage: python -I monitor/appstore.py DATA_DIR [COUNTRIES]   default countries: ua pl de
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.request

URL = "https://rss.marketingtools.apple.com/api/v2/{cc}/apps/top-free/100/apps.json"
UA = "society-monitor-engine (https://github.com/arvened/society-monitor-engine)"
FIELDS = ["day", "country", "rank", "app_id", "name", "developer", "genres"]


def fetch(cc):
    req = urllib.request.Request(URL.format(cc=cc), headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)["feed"]["results"]
        except Exception as e:  # noqa: BLE001
            print(f"{cc}: attempt {attempt + 1} failed: {e}")
            time.sleep(10)
    return []


def main():
    data_dir = sys.argv[1]
    countries = (sys.argv[2] if len(sys.argv) > 2 else "ua pl de").split()
    day = dt.datetime.now(dt.timezone.utc).date().isoformat()
    path = os.path.join(data_dir, "appstore", f"{day[:7]}.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    have = set()
    if os.path.exists(path):
        with open(path, newline="") as fh:
            have = {(r["day"], r["country"]) for r in csv.DictReader(fh)}
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for cc in countries:
            if (day, cc) in have:
                print(f"{cc}: already saved today")
                continue
            res = fetch(cc)
            for i, a in enumerate(res, 1):
                w.writerow({"day": day, "country": cc, "rank": i, "app_id": a.get("id", ""),
                            "name": a.get("name", ""), "developer": a.get("artistName", ""),
                            "genres": "|".join(g.get("name", "") for g in a.get("genres", []))})
            print(f"{cc}: {len(res)} apps")
    return 0


if __name__ == "__main__":
    sys.exit(main())
