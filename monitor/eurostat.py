"""Official people-side benchmark: EU consumer confidence (DG ECFIN surveys, via Eurostat ei_bsco_m).

Monthly, seasonally adjusted balance. Reuse (also commercial) allowed with source acknowledgement:
"Source: Eurostat / European Commission (DG ECFIN), Business and Consumer Surveys".
Output: DATA_DIR/eurostat/consumer_confidence.csv  (month, country, indicator, value)  - full refresh each run.
Usage: python -I monitor/eurostat.py DATA_DIR [GEO ...]   default: PL DE EU27_2020
"""
import csv
import itertools
import json
import os
import sys
import time
import urllib.request

API = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/ei_bsco_m"
# BS-CSMCI = consumer confidence indicator; the others are its building blocks people answer directly.
INDICATORS = ["BS-CSMCI", "BS-FS-LY", "BS-FS-NY", "BS-GES-NY", "BS-UE-NY", "BS-MP-NY"]
UA = "society-monitor-engine (https://github.com/arvened/society-monitor-engine)"


def fetch(geos):
    q = "&".join([f"geo={g}" for g in geos] + [f"indic={i}" for i in INDICATORS] +
                 ["s_adj=SA", "sinceTimePeriod=2015-01", "format=JSON", "lang=en"])
    req = urllib.request.Request(f"{API}?{q}", headers={"User-Agent": UA})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            print(f"attempt {attempt + 1} failed: {e}")
            time.sleep(15)
    raise RuntimeError("Eurostat download failed")


def rows(js):
    ids, sizes = js["id"], js["size"]
    labels = []
    for d in ids:
        idx = js["dimension"][d]["category"]["index"]
        labels.append(sorted(idx, key=idx.get))
    values = js.get("value", {})
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    for combo in itertools.product(*[range(s) for s in sizes]):
        flat = str(sum(c * s for c, s in zip(combo, strides)))
        if flat in values and values[flat] is not None:
            rec = {d: labels[k][combo[k]] for k, d in enumerate(ids)}
            yield {"month": rec["time"], "country": rec["geo"], "indicator": rec["indic"], "value": values[flat]}


def main():
    data_dir = sys.argv[1]
    geos = sys.argv[2:] or ["PL", "DE", "EU27_2020"]
    out = sorted(rows(fetch(geos)), key=lambda r: (r["country"], r["indicator"], r["month"]))
    if not out:
        print("no data returned")
        return 1
    path = os.path.join(data_dir, "eurostat", "consumer_confidence.csv")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["month", "country", "indicator", "value"])
        w.writeheader()
        w.writerows(out)
    last = {(r["country"]): r for r in out if r["indicator"] == "BS-CSMCI"}
    print(f"eurostat: {len(out)} rows; latest confidence: " +
          ", ".join(f"{c} {r['month']}={r['value']}" for c, r in sorted(last.items())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
