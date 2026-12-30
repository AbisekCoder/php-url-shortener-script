import os
import sys
import unittest
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from campaign_url import campaign_url  # noqa: E402


class CampaignUrlTests(unittest.TestCase):
    def test_adds_tags_after_existing_query(self):
        self.assertEqual(
            campaign_url("https://example.com/product?color=blue", "newsletter", "email", "launch"),
            "https://example.com/product?color=blue&utm_source=newsletter&utm_medium=email&utm_campaign=launch",
        )

    def test_replaces_old_tags_and_keeps_fragment(self):
        result = urlsplit(campaign_url(
            "https://example.com/?utm_source=old&x=1&x=2#details", "new source", "qr", "spring", "poster"))
        query = parse_qs(result.query)
        self.assertEqual(result.fragment, "details")
        self.assertEqual(query["utm_source"], ["new source"])
        self.assertEqual(query["utm_content"], ["poster"])
        self.assertEqual(query["x"], ["1", "2"])

    def test_optional_term(self):
        result = urlsplit(campaign_url("https://example.com/", "google", "cpc", "brand", term="url shortener"))
        self.assertEqual(parse_qs(result.query)["utm_term"], ["url shortener"])

    def test_refuses_unsafe_or_incomplete_addresses(self):
        for bad in ("javascript:alert(1)", "example.com", "https://user:pass@example.com", "https://",
                    "ftp://example.com/file", "data:text/html,hi"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                campaign_url(bad, "a", "b", "c")

    def test_refuses_empty_values(self):
        with self.assertRaises(ValueError):
            campaign_url("https://example.com", " ", "qr", "spring")
        with self.assertRaises(ValueError):
            campaign_url("https://example.com", "poster", "qr", "spring", content="")


if __name__ == "__main__":
    unittest.main()
