"""Builds status/latest.md in the data repo: pilot countries, last 7 days vs previous 23.

Usage: python -I monitor/report.py DATA_DIR
Pilot countries: env PILOT (FIPS codes), default "UP PL GM" (Ukraine, Poland, Germany).
Note: tone of world news about events located in a country, not measured public mood.
"""
import csv
import glob
import os
import statistics as st
import sys

NAMES = {"UP": "Ukraine", "PL": "Poland", "GM": "Germany"}


def main() -> int:
    data_dir = sys.argv[1]
    pilot = os.environ.get("PILOT", "UP PL GM").split()
    files = sorted(glob.glob(os.path.join(data_dir, "daily", "*", "*.csv")))[-30:]
    series = {c: [] for c in pilot}
    regions = {}
    for i, f in enumerate(files):
        with open(f, newline="") as fh:
            for r in csv.DictReader(fh):
                if r["country"] not in series:
                    continue
                if not r["adm1"]:
                    series[r["country"]].append((r["day"], float(r["tone"]), float(r["conflict_share"])))
                elif i >= len(files) - 7:
                    x = regions.setdefault(r["adm1"], [0, 0.0])
                    x[0] += int(r["articles"])
                    x[1] += float(r["tone"]) * int(r["articles"])
    out = [f"# Society monitor - latest ({len(files)} days, last day {files[-1][-14:-4] if files else '-'})", "",
           "Average news tone (GDELT, weighted by articles; lower = more negative).", "",
           "| Country | Last 7 days | Previous | Change | Conflict share 7 days |", "|---|---|---|---|---|"]
    for c in pilot:
        s = series[c]
        if len(s) < 8:
            out.append(f"| {NAMES.get(c, c)} | not enough days | | | |")
            continue
        last = st.mean(x[1] for x in s[-7:])
        prev = st.mean(x[1] for x in s[:-7])
        conf = st.mean(x[2] for x in s[-7:])
        out.append(f"| {NAMES.get(c, c)} | {last:.2f} | {prev:.2f} | {last - prev:+.2f} | {conf:.0%} |")
    reg = sorted((v[1] / v[0], k, v[0]) for k, v in regions.items() if v[0] >= 300)
    if reg:
        out += ["", "Regions, last 7 days (>=300 articles), most negative first:", ""]
        out += [f"- {k}: {t:.2f} ({n} articles)" for t, k, n in reg[:10]]
    out += ["", "Data: GDELT Project, https://www.gdeltproject.org", ""]
    os.makedirs(os.path.join(data_dir, "status"), exist_ok=True)
    with open(os.path.join(data_dir, "status", "latest.md"), "w") as fh:
        fh.write("\n".join(out))
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
