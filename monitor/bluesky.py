"""People-side signal from Bluesky: share of public posts on anxiety, economy and security, by language.

Listens to the public Jetstream stream (no auth) for a fixed number of minutes and stores COUNTS ONLY
(no post text, no accounts), so deleted posts are never kept.
Output: DATA_DIR/bluesky/YYYY-MM.csv, one row per (sample, language):
  sampled_at, minutes, lang, posts, anxiety, economy, security, all_posts
Usage: python -I monitor/bluesky.py DATA_DIR [MINUTES]
"""
import asyncio
import csv
import datetime as dt
import json
import os
import sys

import websockets

URLS = [
    "wss://jetstream2.us-east.bsky.network/subscribe?wantedCollections=app.bsky.feed.post",
    "wss://jetstream1.us-west.bsky.network/subscribe?wantedCollections=app.bsky.feed.post",
]
LANGS = ("uk", "pl", "de")
# Lower-case word stems per theme and language. Note: in Ukrainian "тривога" also means air-raid alert,
# so anxiety uses "тривожн" (тривожність, тривожно) instead.
THEMES = {
    "anxiety": {
        "uk": ["тривожн", "страх", "депрес", "стрес", "паніч", "безсонн", "виснаж"],
        "pl": ["lęk", "strach", "depres", "stres", "panik", "bezsenn", "wypalen"],
        "de": ["angst", "depress", "stress", "panik", "schlaflos", "erschöpf", "burnout"],
    },
    "economy": {
        "uk": ["ціни", "цін ", "подорож", "інфляц", "зарплат", "безробіт", "тариф", "оренд"],
        "pl": ["ceny", "cen ", "drożej", "drożeje", "inflac", "pensj", "wypłat", "bezroboc", "czynsz"],
        "de": ["preise", "teuer", "inflation", "gehalt", "lohn", "arbeitslos", "miete", "rezession"],
    },
    "security": {
        "uk": ["обстріл", "ракет", "шахед", "дрон", "мобіліз", "повітряна тривога", "блекаут", "відключен"],
        "pl": ["wojn", "rosj", "dron", "rakiet", "bezpieczeństw", "mobilizac"],
        "de": ["krieg", "russland", "drohne", "rakete", "bundeswehr", "wehrpflicht", "sicherheit"],
    },
}
FIELDS = ["sampled_at", "minutes", "lang", "posts", "anxiety", "economy", "security", "all_posts"]


async def sample(seconds):
    counts = {l: {"posts": 0, "anxiety": 0, "economy": 0, "security": 0} for l in LANGS}
    total = 0
    deadline = asyncio.get_event_loop().time() + seconds
    for url in URLS:
        try:
            async with websockets.connect(url, max_size=2**22, open_timeout=30,
                                          user_agent_header="society-monitor-engine (https://github.com/arvened/society-monitor-engine)") as ws:
                while True:
                    left = deadline - asyncio.get_event_loop().time()
                    if left <= 0:
                        return counts, total
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=min(left, 30))
                    except asyncio.TimeoutError:
                        continue
                    ev = json.loads(raw)
                    c = ev.get("commit") or {}
                    if ev.get("kind") != "commit" or c.get("operation") != "create":
                        continue
                    rec = c.get("record") or {}
                    total += 1
                    langs = rec.get("langs") or []
                    lang = (langs[0] if langs else "").split("-")[0].lower()
                    if lang not in counts:
                        continue
                    text = " " + (rec.get("text") or "").lower() + " "
                    k = counts[lang]
                    k["posts"] += 1
                    for theme, by_lang in THEMES.items():
                        if any(stem in text for stem in by_lang[lang]):
                            k[theme] += 1
        except Exception as e:  # noqa: BLE001  (try the next endpoint)
            print(f"endpoint failed: {url}: {e}")
            if asyncio.get_event_loop().time() >= deadline:
                break
    return counts, total


def main():
    data_dir = sys.argv[1]
    minutes = float(sys.argv[2]) if len(sys.argv) > 2 else 5
    started = dt.datetime.now(dt.timezone.utc).replace(microsecond=0)
    counts, total = asyncio.run(sample(minutes * 60))
    if total == 0:
        print("no events received")
        return 1
    path = os.path.join(data_dir, "bluesky", f"{started:%Y-%m}.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    new = not os.path.exists(path)
    with open(path, "a", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for lang in LANGS:
            w.writerow({"sampled_at": started.isoformat(), "minutes": minutes, "lang": lang,
                        **counts[lang], "all_posts": total})
    print(f"bluesky: {total} posts in {minutes} min; " +
          ", ".join(f"{l}={counts[l]['posts']}" for l in LANGS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
