# Source setup

FOODICU's approved information scope:

- Weibo
- Douyin
- Traditional newsroom websites
- Zhihu, as a separate analysis stream

Excluded: Xiaohongshu, Bilibili, WeChat Official Accounts and Kuaishou.

## Collector behavior

The collector currently supports:

1. RSS/Atom feeds provided by a source.
2. Public HTML listing pages with verified CSS selectors.

Before enabling any source, verify its current terms, robots.txt policy, and page structure. The collector fails closed if it cannot retrieve robots.txt. It uses a descriptive User-Agent, a request timeout, a per-origin robots cache, a delay between content requests, and a per-source item limit.

It stores only the source title, original URL, source metadata, publication/discovery timestamps, a short excerpt, editorial evidence labels and lightweight topic tags. It does not mirror full pages or download media.

## Configure an RSS source

```json
{
  "id": "example-news",
  "name": "Example News",
  "platform": "traditional_news",
  "kind": "rss",
  "feed_url": "https://example.org/feed.xml",
  "enabled": true
}
```

## Configure an HTML listing

```json
{
  "id": "example-news",
  "name": "Example News",
  "platform": "traditional_news",
  "kind": "html",
  "url": "https://example.org/news/",
  "enabled": true,
  "selectors": {
    "item": ".news-item",
    "title": ".title",
    "link": "a",
    "date": ".date",
    "summary": ".summary"
  }
}
```

The selectors above are illustrative, not verified selectors for any real site. Do not enable a source until its actual listing markup has been checked.

## Editorial evidence labels

Records are explicitly labeled by source type:

- `eyewitness_or_user_claim`: social-media posts; allegations are not confirmed facts.
- `newsroom_report`: traditional newsroom reporting.
- `expert_or_community_analysis`: Zhihu analysis and discussion, not official confirmation.

Every newly collected record starts with `verification_status: "unverified"`. Topic tags are rule-based hints, not conclusions. Event association is left empty until a later review or clustering step. Link status starts as `unchecked`; the collector does not probe every article URL.

## Weibo, Douyin and Zhihu

These platforms remain disabled until an official/authorized API or a data provider with an appropriate license is available. FOODICU will not bypass login, CAPTCHA, rate limits or anti-bot controls.

## Run and test locally

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/collect.py
```
