# Source setup

FOODICU monitors four approved information categories: Weibo, Douyin, traditional news websites, and Zhihu (kept as a separate analysis stream). Xiaohongshu, Bilibili, WeChat Official Accounts and Kuaishou are excluded.

## Currently configured sources

- **China Food Safety Network (中国食品安全网):** public homepage headline links. The collector reads the homepage listing only, keeps same-site links whose visible headline matches food-safety keywords, and does not open or archive article pages.
- **China News Service (中国新闻网):** its published Life and Society RSS feeds. These are broad feeds; FOODICU retains only keyword-matching entries.
- **Weibo, Douyin and Zhihu:** disabled pending an official/authorized API or appropriately licensed provider. No login/CAPTCHA bypass or unauthorized scraping is used.

The live collector checks each source's robots.txt before requesting its feed or listing page. If robots.txt cannot be retrieved or disallows the request, that source is skipped. A source being enabled in data/sources.json does not override this runtime check.

## Collector behavior

- Supports RSS/Atom, configured public HTML listings, and same-site headline links from a public homepage.
- Stores titles, original URLs, source identity, publication/discovery timestamps, short summaries where provided, evidence labels and topic tags.
- Does not mirror full pages, fetch linked article pages, download or store images/media, or process videos.
- Uses a descriptive User-Agent, request timeout, robots cache, request delay and per-source item limit.

## Configure an RSS source

    {
      "id": "example-news",
      "name": "Example News",
      "platform": "traditional_news",
      "kind": "rss",
      "feed_url": "https://example.org/feed.xml",
      "enabled": true
    }

## Editorial evidence labels

- eyewitness_or_user_claim: social-media posts; allegations are not confirmed facts.
- newsroom_report: traditional newsroom reporting.
- expert_or_community_analysis: Zhihu analysis and discussion, not official confirmation.

Every new record starts with verification_status: "unverified". Topic tags are rule-based hints, not conclusions. Event association remains empty until review or clustering. Link status starts as unchecked; article URLs are not probed.

## Weibo, Douyin and Zhihu

These platforms remain disabled until an official/authorized API or a data provider with an appropriate license is available. Douyin is text metadata and event clues only if obtained through a permitted channel. FOODICU does not collect, download, save, archive, play, parse, screenshot, transcode or OCR videos.

## Run and test locally

    python -m pip install -r requirements.txt
    python -m unittest discover -s tests -v
    python scripts/collect.py
