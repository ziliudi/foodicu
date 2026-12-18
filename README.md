# FOODICU

Food safety information monitoring and incident memory.

FOODICU focuses on four information categories:

1. **Weibo** — public text clues and statements, when permitted access is available.
2. **Douyin** — text metadata and event clues only, when permitted access is available; no video processing.
3. **Traditional newsrooms** — reporting and follow-up coverage.
4. **Zhihu** — deeper analysis and expert/community discussion, kept distinct from factual reporting.

We intentionally do **not** collect Xiaohongshu, Bilibili, WeChat Official Accounts or Kuaishou.

## Principles

- No paid AI API is required. The initial collector uses deterministic rules.
- Preserve links, titles, dates, source identity, short summaries and relationships between reports.
- Do not treat a viral post, an allegation, or a Zhihu opinion as an established fact.
- Separate user claims, newsroom reporting, official statements and analysis.
- Respect platform terms, robots.txt, rate limits, access controls and copyright. Use official or authorized APIs where required; do not bypass login, CAPTCHA or anti-bot controls.
- No video collection, downloading, storage, playback, parsing, screenshots, transcoding or OCR.
- FOODICU is an index and synthesis product, not a mirror of entire webpages or media files.

## Current automatic sources

- China News Service Life and Society RSS feeds.
- Food Safety News RSS.
- Food Safety Magazine RSS.
- China Food Safety Network is listed but temporarily disabled because the scheduled runner cannot verify its robots.txt; it will only be re-enabled when access permission can be verified.
- All enabled sources are checked against robots.txt at runtime. A source is skipped if permission cannot be verified.
- Weibo, Douyin and Zhihu adapters remain disabled until permitted API/provider access is available.

## Stack

- Astro static site
- Python collection and normalization
- JSON data for the initial version
- GitHub Actions for scheduled collection every eight hours
- Cloudflare Pages for hosting

## Development

    npm install
    npm run dev

Run the collector locally:

    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python scripts/collect.py

## Data

- data/news.json — normalized source records
- data/incidents.json — incident groupings
- data/sources.json — source registry and collection configuration
