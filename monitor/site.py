"""Public showcase page (GitHub Pages): news-background index for pilot countries.

Shows the last 60 days, ending DELAY days ago (full, fresh data stays private).
Usage: python -I monitor/site.py DATA_DIR OUT_DIR
"""
import csv
import datetime as dt
import glob
import html
import os
import statistics as st
import sys

PILOT = [("UP", "Ukraine", "#2563eb"), ("PL", "Poland", "#dc2626"), ("GM", "Germany", "#16a34a")]
DELAY = int(os.environ.get("SITE_DELAY_DAYS", "7"))
WINDOW = 60


def load(data_dir):
    series = {c: {} for c, _, _ in PILOT}
    for f in glob.glob(os.path.join(data_dir, "daily", "*", "*.csv")):
        with open(f, newline="") as fh:
            for r in csv.DictReader(fh):
                if r["country"] in series and not r["adm1"]:
                    series[r["country"]][r["day"]] = (float(r["tone"]), float(r["conflict_share"]))
    return series


def svg(series, days, idx, label, fmt):
    w, h, pl, pr, pt, pb = 720, 260, 48, 12, 12, 28
    vals = [series[c][d][idx] for c, _, _ in PILOT for d in days if d in series[c]]
    if not vals:
        return "<p>No data yet.</p>"
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.1 or 1
    lo, hi = lo - pad, hi + pad
    x = lambda i: pl + i * (w - pl - pr) / max(len(days) - 1, 1)
    y = lambda v: pt + (hi - v) * (h - pt - pb) / (hi - lo)
    out = [f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{html.escape(label)}">']
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        out.append(f'<line x1="{pl}" x2="{w - pr}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>'
                   f'<text x="{pl - 6}" y="{y(v) + 4:.1f}" class="ax" text-anchor="end">{fmt(v)}</text>')
    for i in (0, len(days) // 2, len(days) - 1):
        out.append(f'<text x="{x(i):.1f}" y="{h - 8}" class="ax" text-anchor="middle">{days[i][5:]}</text>')
    for c, name, col in PILOT:
        pts = [f"{x(i):.1f},{y(series[c][d][idx]):.1f}" for i, d in enumerate(days) if d in series[c]]
        if pts:
            out.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{col}" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)


def main():
    data_dir, out_dir = sys.argv[1], sys.argv[2]
    series = load(data_dir)
    all_days = sorted({d for s in series.values() for d in s})
    cutoff = (dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=DELAY)).isoformat()
    days = [d for d in all_days if d <= cutoff][-WINDOW:]
    rows = []
    for c, name, col in PILOT:
        t = [series[c][d][0] for d in days if d in series[c]]
        if len(t) >= 14:
            last, prev = st.mean(t[-7:]), st.mean(t[-14:-7])
            rows.append(f'<tr><td><span class="dot" style="background:{col}"></span>{name}</td>'
                        f"<td>{last:.2f}</td><td>{last - prev:+.2f}</td></tr>")
    legend = " ".join(f'<span><span class="dot" style="background:{col}"></span>{n}</span>' for _, n, col in PILOT)
    period = f"{days[0]} – {days[-1]}" if days else "–"
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Society Monitor — news background by country</title>
<style>
body{{font-family:system-ui,-apple-system,sans-serif;max-width:760px;margin:0 auto;padding:20px;color:#111;line-height:1.5}}
h1{{font-size:1.5rem;margin:.2em 0}} h2{{font-size:1.1rem;margin-top:1.6em}}
.sub{{color:#555}} svg{{width:100%;height:auto}} .grid{{stroke:#e5e7eb}} .ax{{font-size:14px;fill:#6b7280}}
.dot{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px}}
.legend span{{margin-right:14px;font-size:.9rem}} table{{border-collapse:collapse;width:100%}}
td,th{{padding:6px 8px;border-bottom:1px solid #eee;text-align:left}} .note{{background:#f9fafb;padding:12px;border-radius:8px;font-size:.9rem}}
footer{{margin-top:2em;font-size:.8rem;color:#6b7280}}
</style></head><body>
<h1>Society Monitor</h1>
<p class="sub">How the world's news describes events in each country, day by day. Pilot: Ukraine, Poland, Germany. Period: {period} (public view is delayed by {DELAY} days).</p>
<h2>Average news tone (lower = more negative)</h2>
<div class="legend">{legend}</div>
{svg(series, days, 0, "Average news tone", lambda v: f"{v:.1f}")}
<h2>Share of conflict events</h2>
<div class="legend">{legend}</div>
{svg(series, days, 1, "Share of conflict events", lambda v: f"{v:.0%}")}
<h2>Last 7 days vs the week before</h2>
<table><tr><th>Country</th><th>Tone, last 7 days</th><th>Change</th></tr>{"".join(rows)}</table>
<h2>What this is — and is not</h2>
<p class="note">This index measures the news background: the tone of global coverage of events located in a country, weighted by the number of articles. It is not a survey of public mood. Region-level data, all countries, fresh daily figures and expert reports are available on request.</p>
<footer>Data: <a href="https://www.gdeltproject.org">The GDELT Project</a>. Updated daily. Generated {dt.datetime.now(dt.timezone.utc):%Y-%m-%d %H:%M} UTC.</footer>
</body></html>"""
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "index.html"), "w") as fh:
        fh.write(page)
    print(f"site: {len(days)} days, {period}")


if __name__ == "__main__":
    main()
