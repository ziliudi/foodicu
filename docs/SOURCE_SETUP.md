# Source setup

FOODICU's approved information scope:

- Weibo
- Douyin
- Traditional newsroom websites
- Zhihu, for deeper analysis

Excluded by project decision:

- Xiaohongshu
- Bilibili
- WeChat Official Accounts
- Kuaishou

## Current collector support

The first collector supports:

1. RSS/Atom feeds where a source provides one.
2. Public HTML listing pages with stable selectors, where robots.txt and the site's terms permit collection.

To enable a source, edit `data/sources.json`.

For an RSS source:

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

For an HTML listing page, configure CSS selectors:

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

Selectors above are illustrative. Verify the real page structure before enabling a source.

## Weibo and Douyin

These platforms are priority first-hand sources, but their pages and search interfaces may require login, may restrict automated access, and can change frequently. FOODICU will not bypass login, CAPTCHA, rate limits or anti-bot controls.

Implement these integrations only through official/authorized APIs or a data provider whose license permits the intended use. Until then, keep the connectors disabled rather than pretending the collector can reliably retrieve platform content.

## Zhihu

Zhihu is a discovery stream for long-form analysis and professional discussion. Store it with `platform: "zhihu"` and `content_type: "analysis"`. Do not treat an answer or opinion as official confirmation.

## Editorial labels

Keep these categories distinct in future event records:

- eyewitness_or_user_claim
- newsroom_report
- official_statement
- company_response
- expert_or_community_analysis

A high engagement count is not proof of accuracy or severity.

## Run locally

```bash
python -m pip install -r requirements.txt
python scripts/collect.py
```

The collector checks robots.txt before fetching configured URLs, uses a descriptive User-Agent, applies a delay, and stores only a title, URL, source metadata, publication time and short summary. Review each source's terms and copyright conditions before enabling it.
