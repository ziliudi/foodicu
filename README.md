# FOODICU

Food safety information monitoring and incident memory.

FOODICU focuses on three information streams:

1. **Weibo** — first-hand public discussion, clues and official account statements.
2. **Douyin** — first-hand public videos and posts about food-safety incidents.
3. **Traditional newsrooms** — reporting and follow-up coverage.
4. **Zhihu** — deeper analysis and expert/community discussion, kept distinct from factual reporting.

We intentionally do **not** collect Xiaohongshu, Bilibili, WeChat Official Accounts or Kuaishou.

## Principles

- No paid AI API is required. The first version uses deterministic rules.
- Preserve links, titles, dates, source identity, short summaries and relationships between reports.
- Do not treat a viral post, an allegation, or a Zhihu opinion as an established fact.
- Separate eyewitness/user claims, newsroom reporting, official statements and analysis.
- Respect platform terms, robots.txt, rate limits, access controls and copyright. Use official or authorized APIs where required; do not bypass login, CAPTCHA or anti-bot controls.
- FOODICU is an index and synthesis product, not a mirror of entire webpages or media files.

## Stack

- Astro static site
- Python collection and normalization
- JSON data for the initial version
- GitHub Actions for scheduled collection and deployment
- Cloudflare Pages for hosting

## Development

```bash
npm install
npm run dev
```

Run the collector locally:

```bash
python -m pip install -r requirements.txt
python scripts/collect.py
```

The initial collector supports RSS/Atom and configurable public HTML listing pages. Platform-specific Weibo and Douyin integrations must use permitted public access or authorized data providers; no unsupported scraping workaround is included.

## Data

- `data/news.json` — normalized source records
- `data/incidents.json` — incident groupings
- `data/sources.json` — source registry and collection configuration

## Status

Early scaffold. Source adapters, incident matching and review workflows will be expanded incrementally.
