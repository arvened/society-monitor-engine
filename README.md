# society-monitor-engine

Daily monitor of the state of society by location. Engine only; data lives in the private `society-monitor-data` repo.

- Source: [GDELT Project](https://www.gdeltproject.org) daily event files (free for commercial use with attribution).
- `monitor/collect.py`: aggregates every country and region (ADM1) per day: events, articles, average tone, Goldstein scale, conflict share.
- `monitor/report.py`: writes `status/latest.md` for the pilot countries (Ukraine, Poland, Germany).
- `monitor/wiki.py`: people-side signal: Wikipedia pageviews (CC0) on stress, economy, emigration in uk/pl/de.
- `monitor/bluesky.py` + `.github/workflows/bluesky.yml`: every 3 hours, 10-minute sample of public Bluesky posts (Jetstream); counts by language (uk/pl/de) and theme only, no texts stored.
- `monitor/appstore.py`: daily App Store top-100 free apps for ua/pl/de (ranks only, no artwork).
- `monitor/eurostat.py`: EU consumer confidence (DG ECFIN via Eurostat ei_bsco_m) for PL, DE, EU — monthly benchmark.
- `monitor/site.py`: public showcase page (GitHub Pages), 7-day delay.
- `.github/workflows/collect.yml`: runs daily; manual run with dates = backfill; then publishes the page.

Tone measures how world news describes events in a place, not measured public mood. It becomes a mood index only after checking against independent polls.
