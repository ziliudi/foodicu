# Source setup

FOODICU monitors four approved information categories: Weibo, Douyin, traditional news websites, and Zhihu (kept as a separate analysis stream). Xiaohongshu, Bilibili, WeChat Official Accounts and Kuaishou are excluded.

## Currently configured sources

- **China News Service (中国新闻网):** published Life and Society RSS feeds. These are broad feeds; FOODICU keeps only food-safety keyword matches.
- **Food Safety News:** specialist English-language food-safety newsroom RSS.
- **Food Safety Magazine:** specialist English-language food-safety publication RSS.
- **China Food Safety Network (中国食品安全网):** temporarily disabled because the scheduled runner could not verify its robots.txt. Re-enable only after access permission can be verified.
- **Weibo, Douyin and Zhihu:** disabled pending an official/authorized API or appropriately licensed provider. No login/CAPTCHA bypass or unauthorized scraping.

The live collector checks each enabled source's robots.txt before requesting its feed or listing page. If robots.txt cannot be retrieved or disallows the request, that source is skipped. A source being enabled in data/sources.json does not override this runtime check.

## Collector behavior

- Supports RSS/Atom, configured public HTML listings, and same-site headline links from a public homepage.
- Stores titles, original URLs, source identity, publication/discovery timestamps, short summaries where provided, evidence labels and topic tags.
- Uses Chinese and English food-safety keywords.
- Does not mirror full pages, fetch linked article pages, download or store images/media, or process videos.
- Uses a descriptive User-Agent, request timeout, robots cache, request delay and per-source item limit.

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
