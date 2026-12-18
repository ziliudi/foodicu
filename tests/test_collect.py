import unittest

from scripts.collect import classify_record, make_record, normalize_url, parse_date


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

    def test_platform_evidence_labels_are_distinct(self):
        self.assertEqual(classify_record("zhihu", "食品安全分析", "")[:2],
                         ("analysis", "expert_or_community_analysis"))
        self.assertEqual(classify_record("weibo", "食品安全爆料", "")[:2],
                         ("social_post", "eyewitness_or_user_claim"))
        self.assertEqual(classify_record("traditional_news", "食品安全报道", "")[:2],
                         ("report", "newsroom_report"))

    def test_date_is_normalized(self):
        self.assertEqual(parse_date("2026-12-18T10:00:00+08:00"),
                         "2026-12-18T02:00:00+00:00")
        self.assertIsNone(parse_date("not-a-date"))


if __name__ == "__main__":
    unittest.main()
