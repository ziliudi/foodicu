#!/usr/bin/env python3
"""Collect permitted public RSS/Atom feeds and configured HTML listing pages.

FOODICU stores source metadata and short excerpts, not copies of full pages.
This collector never automates login-only platforms or bypasses access controls.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

import feedparser
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
SOURCES_FILE = ROOT / "data" / "sources.json"
NEWS_FILE = ROOT / "data" / "news.json"
USER_AGENT = "FOODICU/0.2 (+https://github.com/ziliudi/foodicu; respectful public-interest index)"
TIMEOUT = 20
DELAY_SECONDS = 2
MAX_ITEMS_PER_SOURCE = 100
MAX_SUMMARY_LENGTH = 500
TRACKING_PARAMS = {"spm", "from", "source", "ref", "fbclid", "gclid"}
FOOD_KEYWORDS = (
    "食品安全", "食物中毒", "食品污染", "食品抽检", "抽检不合格",
    "食品召回", "农药残留", "兽药残留", "非法添加", "校园食品",
    "食品添加剂", "变质食品", "食品过期", "食源性疾病", "餐饮卫生", "食品安全事故",
    "食品安全风险", "不合格食品", "食品安全问题", "食品安全法",
    "三聚氰胺", "地沟油", "瘦肉精", "毒奶粉", "毒食品", "霉菌毒素",
    "黄曲霉毒素", "大肠杆菌", "沙门氏菌", "李斯特菌", "诺如病毒",
    "致病菌", "食品标签", "保质期", "过期食品", "冷链食品",
    "农产品质量安全", "食用农产品", "餐饮服务食品安全", "食品生产许可",
    "食品经营许可", "食品安全事故", "食品安全事件"
)
FOOD_SUBJECT_RE = re.compile(
    r"食品|食用农产品|农产品|餐饮|校园餐|学校食堂|乳制品|奶制品|肉制品|"
    r"水产品|粮油|保健食品|婴幼儿配方|食用油|饮料|酒类"
)
FOOD_RISK_RE = re.compile(
    r"抽检|不合格|召回|通报|检出|超标|残留|污染|中毒|违法|处罚|"
    r"查处|整治|检查|监管|过期|变质|标签|添加剂|致病菌|细菌|毒素|投诉|"
    r"调查|事故|问题|不符合|不达标|下架|封存|销毁|专项|隐患|卫生|违规"
)

def is_food_safety_item(source: dict, title: str, summary: str) -> bool:
    text = f"{title} {summary}".strip()
    if any(word in text for word in FOOD_KEYWORDS):
        return True
    # Dedicated food-safety publications can use broad food-industry headlines.
    if source.get("id") in {"cqn-home", "cnfood-home", "cfsn-home", "cfnews-food-safety"}:
        return bool(FOOD_SUBJECT_RE.search(text))
    # General news feeds need both a food-related subject and a risk/regulatory signal.
    return bool(FOOD_SUBJECT_RE.search(text) and FOOD_RISK_RE.search(text))
TOPIC_RULES = {
    "抽检与召回": ("抽检", "不合格", "召回", "检出", "监督检查"),
    "污染与添加": ("污染", "农药残留", "兽药残留", "非法添加", "添加剂"),
    "校园与集体供餐": ("校园", "学校食堂", "幼儿园", "集体供餐"),
    "餐饮与外卖": ("餐饮", "外卖", "后厨", "餐馆", "食堂"),
    "食源性疾病": ("食物中毒", "食源性疾病", "腹泻", "呕吐"),
    "企业与产品": ("食品企业", "食品生产", "食品经营", "品牌", "产品"),
    "致病菌与食源性疾病": ("食物中毒", "食源性疾病", "大肠杆菌", "沙门氏菌", "李斯特菌", "诺如病毒", "致病菌"),
    "标签与保质期": ("食品标签", "保质期", "过期食品", "虚假标注"),
    "农产品与种养殖": ("农产品质量安全", "食用农产品", "农药残留", "兽药残留")
}
ROBOTS_CACHE: dict[str, list[str] | None] = {}

session = requests.Session()
session.headers.update({"User-Agent": USER_AGENT})


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def parse_date(value: str) -> str | None:
    """Normalize common RSS date strings; preserve unknown values as null."""
    if not value:
        return None
    try:
        dt = parsedate_to_datetime(value)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        pass
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError, OverflowError):
        return None


def allowed_by_robots(url: str) -> bool:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    robots_url = f"{origin}/robots.txt"
    if origin not in ROBOTS_CACHE:
        try:
            response = session.get(robots_url, timeout=TIMEOUT)
            # RFC 9309: a genuinely unavailable robots.txt (4xx) permits
            # access, while server/network errors mean the policy is unreachable.
            # Keep explicit access-denied and rate-limit responses fail-closed.
            if response.status_code in (401, 403, 429, 451):
                print(f"[robots] {origin}: HTTP {response.status_code}; fail closed", file=sys.stderr)
                ROBOTS_CACHE[origin] = None
            elif 400 <= response.status_code < 500:
                print(f"[robots] {origin}: HTTP {response.status_code}; no robots file, allowed by RFC 9309")
                ROBOTS_CACHE[origin] = []
            else:
                response.raise_for_status()
                ROBOTS_CACHE[origin] = response.text.splitlines()
        except requests.RequestException as exc:
            print(f"[robots] {origin}: could not retrieve robots.txt ({exc}); fail closed", file=sys.stderr)
            ROBOTS_CACHE[origin] = None
    lines = ROBOTS_CACHE[origin]
    if lines is None:
        print(f"[skip] unable to verify robots.txt for {origin}", file=sys.stderr)
        return False

    # Use urllib's parser against the fetched text, while retaining our explicit UA.
    import urllib.robotparser
    parser = urllib.robotparser.RobotFileParser()
    parser.set_url(robots_url)
    parser.parse(lines)
    return parser.can_fetch(USER_AGENT, url)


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
    """Remove fragments and common tracking parameters without changing content URLs."""
    parts = urlsplit((url or "").strip())
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
             if key.lower() not in TRACKING_PARAMS and not key.lower().startswith("utm_")]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path,
                       urlencode(query, doseq=True), ""))


def classify_record(platform: str, title: str, summary: str) -> tuple[str, str, list[str]]:
    text = f"{title} {summary}".lower()
    topics = [name for name, words in TOPIC_RULES.items() if any(word.lower() in text for word in words)]
    if platform == "zhihu":
        return "analysis", "expert_or_community_analysis", topics
    if platform in ("weibo", "douyin"):
        return "social_post", "eyewitness_or_user_claim", topics
    return "report", "newsroom_report", topics


def make_record(source: dict, title: str, url: str, published: str = "",
                summary: str = "", author: str = "") -> dict | None:
    title = re.sub(r"\s+", " ", title or "").strip()
    url = normalize_url(url)
    summary = re.sub(r"\s+", " ", summary or "").strip()
    if not title or urlsplit(url).scheme not in ("http", "https") or not urlsplit(url).netloc:
        return None
    if not is_food_safety_item(source, title, summary):
        return None

    platform = source.get("platform", "traditional_news")
    content_type, evidence_type, topics = classify_record(platform, title, summary)
    stable = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    return {
        "id": f"{source.get('id', 'source')}-{stable}",
        "title": title,
        "url": url,
        "source_id": source.get("id"),
        "source_name": source.get("name"),
        "platform": platform,
        "content_type": content_type,
        "evidence_type": evidence_type,
        "verification_status": "unverified",
        "topic_tags": topics,
        "event_id": None,
        "link_status": "unchecked",
        "author": author or None,
        "published_at": parse_date(published),
        "discovered_at": now_iso(),
        "summary": summary[:MAX_SUMMARY_LENGTH] or None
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
        print(f"[feed] {source.get('id')}: HTTP {response.status_code}, {len(parsed.entries)} entries, content-type={response.headers.get('Content-Type', 'unknown')}, bozo={bool(parsed.bozo)}")
    except requests.RequestException as exc:
        print(f"[error] feed {feed_url}: {exc}", file=sys.stderr)
        return []

    records = []
    unmatched_titles = []
    entries = parsed.entries[:MAX_ITEMS_PER_SOURCE]
    for entry in entries:
        link = entry.get("link", "")
        title = entry.get("title", "")
        raw_summary = entry.get("summary") or entry.get("description") or ""
        if not raw_summary and entry.get("content"):
            raw_summary = " ".join(part.get("value", "") for part in entry.get("content", []))
        summary = BeautifulSoup(raw_summary, "html.parser").get_text(" ", strip=True)
        published = entry.get("published") or entry.get("updated") or ""
        author = entry.get("author", "")
        record = make_record(source, title, link, published, summary, author)
        if record:
            records.append(record)
        elif title and len(unmatched_titles) < 5:
            unmatched_titles.append(re.sub(r"\\s+", " ", title).strip()[:100])
    print(f"[match] {source.get('id')}: {len(records)}/{len(entries)} food-safety records")
    if not records and unmatched_titles:
        print(f"[diagnostic] {source.get('id')} unmatched title samples: " + " | ".join(unmatched_titles))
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
    for item in soup.select(selectors["item"])[:MAX_ITEMS_PER_SOURCE]:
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


def collect_html_links(source: dict) -> list[dict]:
    """Index food-safety headline links from a public homepage, without opening articles."""
    listing_url = source.get("url", "")
    html = get_html(listing_url)
    if not html:
        return []

    listing_host = (urlsplit(listing_url).hostname or "").lower()
    soup = BeautifulSoup(html, "html.parser")
    records = []
    seen = set()
    for anchor in soup.select("a[href]"):
        href = anchor.get("href", "").strip()
        title = anchor.get_text(" ", strip=True)
        if not href or not title:
            continue
        target = normalize_url(urljoin(listing_url, href))
        parts = urlsplit(target)
        if parts.scheme not in ("http", "https") or (parts.hostname or "").lower() != listing_host:
            continue
        path_lower = parts.path.lower()
        if any(token in path_lower for token in ("/video", "/videos", "/live")):
            continue
        if path_lower.endswith((".mp4", ".mov", ".m3u8", ".avi", ".webm")) or target in seen:
            continue
        seen.add(target)
        record = make_record(source, title, target)
        if record:
            records.append(record)
            if len(records) >= MAX_ITEMS_PER_SOURCE:
                break
    return records


def merge_record(old: dict, new: dict) -> dict:
    """Preserve first discovery time and enrich only empty metadata fields."""
    for key, value in new.items():
        if key == "discovered_at":
            continue
        if old.get(key) in (None, "", [], {}) and value not in (None, "", [], {}):
            old[key] = value
    return old


def main() -> None:
    config = json.loads(SOURCES_FILE.read_text(encoding="utf-8"))
    existing = json.loads(NEWS_FILE.read_text(encoding="utf-8"))
    by_url = {normalize_url(item.get("url", "")): item for item in existing if item.get("url")}
    for source in config.get("sources", []):
        if not source.get("enabled"):
            continue
        kind = source.get("kind")
        if kind in ("rss", "atom"):
            found = collect_feed(source)
        elif kind == "html":
            found = collect_html(source)
        elif kind == "html_links":
            found = collect_html_links(source)
        else:
            print(f"[info] {source.get('id')}: adapter not enabled ({kind})")
            continue
        for item in found:
            if item["url"] in by_url:
                by_url[item["url"]] = merge_record(by_url[item["url"]], item)
            else:
                by_url[item["url"]] = item

    records = sorted(
        by_url.values(),
        key=lambda item: item.get("published_at") or item.get("discovered_at") or "",
        reverse=True
    )
    NEWS_FILE.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"FOODICU: {len(records)} unique records in {NEWS_FILE}")


if __name__ == "__main__":
    main()
