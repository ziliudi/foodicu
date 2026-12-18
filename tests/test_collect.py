import unittest
from unittest.mock import patch

from scripts.collect import ROBOTS_CACHE, allowed_by_robots, classify_record, collect_html_links, is_food_safety_item, make_record, normalize_url, parse_date


class CollectorTests(unittest.TestCase):
    def test_normalize_url_removes_tracking_and_fragment(self):
        self.assertEqual(
            normalize_url("HTTPS://Example.com/story?id=7&utm_source=feed#top"),
            "https://example.com/story?id=7"
        )

    def test_food_keyword_filter(self):
        source = {"id": "news", "platform": "traditional_news"}
        self.assertIsNone(make_record(source, "天气预报", "https://example.com/a"))
        self.assertIsNotNone(make_record(source, "食品安全抽检通报", "https://example.com/b"))

    def test_chinese_food_safety_keywords_are_detected(self):
        source = {"id": "chinese-news", "platform": "traditional_news"}
        record = make_record(source, "市场监管部门通报：抽检发现食品中检出沙门氏菌", "https://example.com/a")
        self.assertIsNotNone(record)
        self.assertIn("抽检与召回", record["topic_tags"])
        self.assertIn("致病菌与食源性疾病", record["topic_tags"])

    def test_specialist_chinese_food_news_uses_food_headline_filter(self):
        specialist = {"id": "cnfood-home", "platform": "traditional_news"}
        general = {"id": "chinanews-life", "platform": "traditional_news"}
        self.assertIsNotNone(make_record(specialist, "食品产业质量观察", "https://example.com/a"))
        self.assertIsNone(make_record(general, "食品产业质量观察", "https://example.com/b"))

    def test_general_rss_accepts_food_subject_plus_risk_signal(self):
        source = {"id": "chinanews-life", "platform": "traditional_news"}
        self.assertTrue(is_food_safety_item(source, "市场监管部门公布食品抽检结果", ""))
        self.assertTrue(is_food_safety_item(source, "学校食堂开展专项检查", "发现食品安全隐患"))
        self.assertTrue(is_food_safety_item(source, "肉制品检出兽药残留", ""))
        self.assertFalse(is_food_safety_item(source, "食品产业发展论坛举行", ""))
        self.assertFalse(is_food_safety_item(source, "我国不断提升农业综合产能和质量效益", "保障粮食和重要农产品稳定安全供给"))
        self.assertFalse(is_food_safety_item(source, "暴雨天气预警", ""))

    def test_platform_evidence_labels_are_distinct(self):
        self.assertEqual(classify_record("zhihu", "食品安全分析", "")[:2],
                         ("analysis", "expert_or_community_analysis"))
        self.assertEqual(classify_record("weibo", "食品安全爆料", "")[:2],
                         ("social_post", "eyewitness_or_user_claim"))
        self.assertEqual(classify_record("traditional_news", "食品安全报道", "")[:2],
                         ("report", "newsroom_report"))


    @patch("scripts.collect.session.get")
    def test_robots_404_means_no_policy_and_is_allowed(self, get):
        class Response:
            status_code = 404
            text = "not found"
            def raise_for_status(self):
                return None
        get.return_value = Response()
        ROBOTS_CACHE.clear()
        self.assertTrue(allowed_by_robots("https://rsshub.app/example/feed"))
        ROBOTS_CACHE.clear()

    @patch("scripts.collect.session.get")
    def test_robots_403_fails_closed(self, get):
        class Response:
            status_code = 403
            text = "forbidden"
            def raise_for_status(self):
                return None
        get.return_value = Response()
        ROBOTS_CACHE.clear()
        self.assertFalse(allowed_by_robots("https://blocked.example/feed"))
        ROBOTS_CACHE.clear()

    def test_date_is_normalized(self):
        self.assertEqual(parse_date("2026-12-18T10:00:00+08:00"),
                         "2026-12-18T02:00:00+00:00")
        self.assertIsNone(parse_date("not-a-date"))

    @patch("scripts.collect.get_html")
    def test_homepage_link_collector_keeps_same_site_food_headlines_only(self, get_html):
        get_html.return_value = """
        <a href="/story/1">食品安全抽检发现不合格产品</a>
        <a href="https://other.example/story">食品安全新闻</a>
        <a href="/video/123">食品安全现场视频</a>
        <a href="/story/2">天气预报</a>
        """
        source = {
            "id": "cfsn",
            "name": "中国食品安全网",
            "platform": "traditional_news",
            "url": "https://www.cfsn.cn/"
        }
        records = collect_html_links(source)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["url"], "https://www.cfsn.cn/story/1")
        self.assertEqual(records[0]["verification_status"], "unverified")


if __name__ == "__main__":
    unittest.main()
