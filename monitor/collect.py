"""Society monitor: daily GDELT 1.0 events -> aggregates by country and region (ADM1).

Global collection, local split: every country is aggregated, the report highlights pilot countries.
Source: GDELT Project (https://www.gdeltproject.org) - free for commercial use with attribution.

Usage: python -I monitor/collect.py DATA_DIR [YYYY-MM-DD ...]
No dates = yesterday (UTC). Days already in DATA_DIR are skipped.
"""
import csv
import datetime as dt
import io
import os
import sys
import time
import urllib.request
import zipfile
from collections import defaultdict

URL = "https://data.gdeltproject.org/events/{d}.export.CSV.zip"
FIELDS = ["day", "country", "adm1", "events", "articles", "tone", "goldstein", "conflict_share"]


def fetch(day: str) -> bytes:
    url = URL.format(d=day.replace("-", ""))
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=180) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            code = getattr(e, "code", None)
            if code == 404:
                raise FileNotFoundError(url) from e
            time.sleep(20 * (attempt + 1))
    raise RuntimeError(f"download failed: {url}")


def aggregate(raw: bytes, day: str):
    acc = defaultdict(lambda: [0, 0, 0.0, 0.0, 0])  # events, articles, tone*w, gold*w, conflict w
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        with z.open(z.namelist()[0]) as f:
            for line in io.TextIOWrapper(f, encoding="utf-8", errors="ignore"):
                p = line.rstrip("\n").split("\t")
                if len(p) < 58 or not p[51]:
                    continue
                try:
                    w = int(p[33] or 0)
                    tone = float(p[34])
                    gold = float(p[30] or 0)
                    quad = int(p[29] or 0)
                except ValueError:
                    continue
                if w <= 0:
                    continue
                country, adm = p[51], p[52]
                keys = [(country, "")]
                if len(adm) == 4 and adm.startswith(country):
                    keys.append((country, adm))
                for k in keys:
                    a = acc[k]
                    a[0] += 1
                    a[1] += w
                    a[2] += tone * w
                    a[3] += gold * w
                    if quad in (3, 4):
                        a[4] += w
    rows = []
    for (country, adm), a in sorted(acc.items()):
        rows.append({
            "day": day, "country": country, "adm1": adm, "events": a[0], "articles": a[1],
            "tone": round(a[2] / a[1], 3), "goldstein": round(a[3] / a[1], 3),
            "conflict_share": round(a[4] / a[1], 4),
        })
    return rows


def out_path(data_dir: str, day: str) -> str:
    return os.path.join(data_dir, "daily", day[:4], f"{day}.csv")


def main() -> int:
    data_dir = sys.argv[1]
    days = sys.argv[2:] or [(dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)).isoformat()]
    done = 0
    for day in days:
        path = out_path(data_dir, day)
        if os.path.exists(path):
            print(f"{day}: already collected")
            continue
        try:
            rows = aggregate(fetch(day), day)
        except FileNotFoundError:
            print(f"{day}: file not published yet")
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=FIELDS)
            w.writeheader()
            w.writerows(rows)
        print(f"{day}: {len(rows)} rows")
        done += 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
