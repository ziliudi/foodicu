#!/usr/bin/env python3
"""Collect permitted public RSS/Atom feeds and configured HTML listing pages.

This script deliberately does not automate login-only social platforms or bypass
CAPTCHA, rate limits, robots rules, or other access controls.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
import urllib.robotparser
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urljoin, urlparse

import feedparser
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "data" / "sources.json"
NEWS_FILE = ROOT / "data" / "news.json"
USER_AGENT = "FOODICU/0.1 (+https://github.com/ziliudi/foodicu; respectful public-interest index)"
TIMEOUT = 20
DELAY_SECONDS = 2
FOOD_KEYWORDS = (
    "食品安全", "食物中毒", "食品污染", "食品抽检", "抽检不合格",
    "食品召回", "农药残留", "兽药残留", "非法添加", "校园食品",
    "食堂", "食品添加剂", "变质食品", "食品过期", "食品企业",
    "食品生产", "食品经营", "食源性疾病", "餐饮卫生"
)

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def allowed_by_robots(url: str) -> bool:
    parts = urlparse(url)
    robots_url = f"{parts.scheme}://{parts.netloc}/robots.txt"
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    try:
        parser.read()
        return parser.can_fetch(USER_AGENT, url)
    except Exception:
        # Fail closed when robots policy cannot be checked.
        print(f"[skip] unable to verify robots.txt for {url}", file=sys.stderr)
        return False


def get_html(url: str) -> str | None:
    if not allowed_by_robots(url):
        print(f"[skip] robots.txt disallows or cannot verify: {url}")
        return None
    try:
        response = session.get(url, timeout=TIMEOUT)
        response.raise_for_status()
        response.encoding = response.apparent_encoding or response.encoding
        time.sleep(DELAY_SECONDS)
        return response.text
    except requests.RequestException as exc:
        print(f"[error] {url}: {exc}", file=sys.stderr)
        return None


def normalize_url(url: str) -> str:
    return url.split("#", 1)[0].strip()


def make_record(source: dict, title: str, url: str, published: str = "",
                summary: str = "", author: str = "") -> dict | None:
    title = re.sub(r"\s+", " ", title or "").strip()
    url = normalize_url(url)
    summary = re.sub(r"\s+", " ", summary or "").strip()
    if not title or not url.startswith(("http://", "https://")):
        return None
    haystack = f"{title} {summary}"
    if not any(word in haystack for word in FOOD_KEYWORDS):
        return None

    platform = source.get("platform", "traditional_news")
    content_type = "analysis" if platform == "zhihu" else "report"
    if platform in ("weibo", "douyin"):
        content_type = "social_post"

    stable = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"{source.get('id', 'source')}-{stable}",
        "title": title,
        "url": url,
        "source_id": source.get("id"),
        "source_name": source.get("name"),
        "platform": platform,
        "content_type": content_type,
        "author": author or None,
        "published_at": published or None,
        "discovered_at": now_iso(),
        "summary": summary[:500] or None
    }


def collect_feed(source: dict) -> list[dict]:
    feed_url = source.get("feed_url") or source.get("url")
    if not feed_url or not allowed_by_robots(feed_url):
        print(f"[skip] feed unavailable or disallowed: {source.get('id')}")
        return []
    try:
        response = session.get(feed_url, timeout=TIMEOUT)
        response.raise_for_status()
        parsed = feedparser.parse(response.content)
    except requests.RequestException as exc:
        print(f"[error] feed {feed_url}: {exc}", file=sys.stderr)
        return []

    records = []
    for entry in parsed.entries[:100]:
        link = entry.get("link", "")
        title = entry.get("title", "")
        summary = BeautifulSoup(entry.get("summary", ""), "html.parser").get_text(" ", strip=True)
        published = entry.get("published") or entry.get("updated") or ""
        author = entry.get("author", "")
        record = make_record(source, title, link, published, summary, author)
        if record:
            records.append(record)
    time.sleep(DELAY_SECONDS)
    return records


def collect_html(source: dict) -> list[dict]:
    url = source.get("url")
    selectors = source.get("selectors") or {}
    required = ("item", "title", "link")
    if not url or any(not selectors.get(key) for key in required):
        print(f"[skip] HTML selectors not configured: {source.get('id')}")
        return []
    html = get_html(url)
    if not html:
        return []
    soup = BeautifulSoup(html, "html.parser")
    records = []
    for item in soup.select(selectors["item"])[:100]:
        title_node = item.select_one(selectors["title"])
        link_node = item.select_one(selectors["link"])
        if not title_node or not link_node:
            continue
        href = link_node.get("href", "")
        full_url = urljoin(url, href)
        date_node = item.select_one(selectors["date"]) if selectors.get("date") else None
        summary_node = item.select_one(selectors["summary"]) if selectors.get("summary") else None
        record = make_record(
            source,
            title_node.get_text(" ", strip=True),
            full_url,
            date_node.get_text(" ", strip=True) if date_node else "",
            summary_node.get_text(" ", strip=True) if summary_node else ""
        )
        if record:
            records.append(record)
    return records


def main() -> None:
    config = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    existing = json.loads(NEWS_FILE.read_text(encoding="utf-8"))
    by_url = {item.get("url"): item for item in existing if item.get("url")}
    for source in config.get("sources", []):
        if not source.get("enabled"):
            continue
        kind = source.get("kind")
        if kind in ("rss", "atom"):
            found = collect_feed(source)
        elif kind == "html":
            found = collect_html(source)
        else:
            print(f"[info] {source.get('id')}: adapter not enabled ({kind})")
            continue
        for item in found:
            # Keep the earliest discovery record and enrich only missing fields.
            if item["url"] in by_url:
                old = by_url[item["url"]]
                for key, value in item.items():
                    if not old.get(key) and value:
                        old[key] = value
            else:
                by_url[item["url"]] = item

    records = sorted(by_url.values(), key=lambda x: x.get("published_at") or x.get("discovered_at") or "", reverse=True)
    NEWS_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"FOODICU: {len(records)} unique records in {NEWS_FILE}")


if __name__ == "__main__":
    main()
