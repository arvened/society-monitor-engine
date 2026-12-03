"""People-side signal: how often people in a language read Wikipedia articles on stress, money and leaving.

Source: Wikimedia Analytics API (pageviews, user agents only). Data licence: CC0 1.0.
Output: DATA_DIR/wiki/daily.csv  (day, lang, theme, views, per_million)
        per_million = theme views per million of all user views of that Wikipedia that day.
Usage: python -I monitor/wiki.py DATA_DIR [START_YYYY-MM-DD]
Default START = 60 days ago (refreshes recent days; older rows are kept).
"""
import csv
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request

UA = "society-monitor-engine/0.1 (https://github.com/arvened/society-monitor-engine)"
API = "https://wikimedia.org/api/rest_v1/metrics/pageviews"

# Theme -> article titles per Wikipedia language (uk = Ukrainian, pl = Polish, de = German).
THEMES = {
    "anxiety": {
        "uk": ["Тривожність", "Депресія", "Стрес", "Безсоння", "Панічна атака"],
        "pl": ["Lęk", "Depresja", "Stres", "Bezsenność", "Atak paniki"],
        "de": ["Angst", "Depression", "Stress", "Schlafstörung", "Panikattacke"],
    },
    "economy": {
        "uk": ["Інфляція", "Безробіття", "Девальвація"],
        "pl": ["Inflacja", "Bezrobocie", "Recesja"],
        "de": ["Inflation", "Arbeitslosigkeit", "Rezession"],
    },
    "emigration": {
        "uk": ["Еміграція", "Тимчасовий захист"],
        "pl": ["Emigracja"],
        "de": ["Auswanderung"],
    },
}
FIELDS = ["day", "lang", "theme", "views", "per_million"]


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            if getattr(e, "code", None) == 404:
                return None
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


def series(url):
    data = get(url)
    out = {}
    for it in (data or {}).get("items", []):
        day = f"{it['timestamp'][:4]}-{it['timestamp'][4:6]}-{it['timestamp'][6:8]}"
        out[day] = out.get(day, 0) + int(it["views"])
    return out, data is not None


def main():
    data_dir = sys.argv[1]
    today = dt.datetime.now(dt.timezone.utc).date()
    start = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else today - dt.timedelta(days=60)
    end = today - dt.timedelta(days=1)
    s, e = start.strftime("%Y%m%d00"), end.strftime("%Y%m%d00")
    rows, missing = {}, []
    langs = sorted({l for t in THEMES.values() for l in t})
    totals = {}
    for lang in langs:
        totals[lang], _ = series(f"{API}/aggregate/{lang}.wikipedia/all-access/user/daily/{s}/{e}")
    for theme, by_lang in THEMES.items():
        for lang, titles in by_lang.items():
            acc = {}
            for title in titles:
                t = urllib.parse.quote(title.replace(" ", "_"), safe="")
                v, ok = series(f"{API}/per-article/{lang}.wikipedia/all-access/user/{t}/daily/{s}/{e}")
                if not ok:
                    missing.append(f"{lang}:{title}")
                for d, n in v.items():
                    acc[d] = acc.get(d, 0) + n
                time.sleep(0.2)
            for d, n in acc.items():
                tot = totals[lang].get(d)
                if tot:
                    rows[(d, lang, theme)] = {"day": d, "lang": lang, "theme": theme, "views": n,
                                              "per_million": round(n * 1e6 / tot, 3)}
    path = os.path.join(data_dir, "wiki", "daily.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    old = {}
    if os.path.exists(path):
        with open(path, newline="") as fh:
            for r in csv.DictReader(fh):
                old[(r["day"], r["lang"], r["theme"])] = r
    old.update(rows)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        w.writeheader()
        for k in sorted(old):
            w.writerow(old[k])
    with open(os.path.join(data_dir, "wiki", "missing.txt"), "w") as fh:
        fh.write("\n".join(missing) + ("\n" if missing else ""))
    print(f"wiki: {len(rows)} rows updated ({start}..{end}), total {len(old)}; missing articles: {len(missing)}")


if __name__ == "__main__":
    sys.exit(main())
