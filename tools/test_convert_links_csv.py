import contextlib
import csv
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import convert_links_csv as tool  # noqa: E402


def numbered(rows):
    return [(index + 2, row) for index, row in enumerate(rows)]


class ConvertTests(unittest.TestCase):
    def test_yourls_export(self):
        fields = ["keyword", "url", "title", "timestamp", "ip", "clicks"]
        rows = numbered([
            {"keyword": "sale", "url": "https://example.com/sale", "title": "Sale", "ip": "203.0.113.9", "clicks": "5"},
            {"keyword": "a", "url": "https://example.com/a", "title": "One letter"},
        ])
        links, skipped, notes = tool.convert(rows, fields)
        self.assertEqual(links, [{"url": "https://example.com/sale", "slug": "sale", "title": "Sale"}])
        self.assertEqual(skipped[0]["line"], 3)
        self.assertIn("shorter than 2", skipped[0]["reason"])
        self.assertIn("ending: column 'keyword'", notes)

    def test_ending_taken_from_short_address(self):
        fields = ["long_url", "link", "title"]
        rows = numbered([
            {"long_url": "https://example.com/page", "link": "https://bit.ly/3abcXYZ", "title": "Page"},
            {"long_url": "https://example.com/two", "link": "bit.ly/my-link", "title": ""},
        ])
        links, skipped, _ = tool.convert(rows, fields)
        self.assertEqual([item["slug"] for item in links], ["3abcXYZ", "my-link"])
        self.assertEqual(skipped, [])

    def test_bad_addresses_are_skipped(self):
        fields = ["url", "slug"]
        rows = numbered([
            {"url": "javascript:alert(1)", "slug": "bad1"},
            {"url": "example.com/no-scheme", "slug": "bad2"},
            {"url": "", "slug": "bad3"},
            {"url": "https://example.com/has space", "slug": "bad4"},
            {"url": "https://example.com/ok", "slug": "good"},
        ])
        links, skipped, _ = tool.convert(rows, fields)
        self.assertEqual([item["slug"] for item in links], ["good"])
        self.assertEqual(len(skipped), 4)

    def test_duplicate_and_invalid_endings(self):
        fields = ["url", "slug"]
        rows = numbered([
            {"url": "https://example.com/1", "slug": "same"},
            {"url": "https://example.com/2", "slug": "same"},
            {"url": "https://example.com/3", "slug": "has.dot"},
            {"url": "https://example.com/4", "slug": "x" * 61},
        ])
        links, skipped, _ = tool.convert(rows, fields)
        self.assertEqual(len(links), 1)
        self.assertEqual([item["line"] for item in skipped], [3, 4, 5])

    def test_random_endings_keeps_rows(self):
        fields = ["url", "slug"]
        rows = numbered([{"url": "https://example.com/3", "slug": "has.dot"}])
        links, skipped, _ = tool.convert(rows, fields, random_endings=True)
        self.assertEqual(links, [{"url": "https://example.com/3", "slug": "", "title": ""}])
        self.assertEqual(skipped, [])

    def test_long_title_is_shortened_and_blank_lines_ignored(self):
        fields = ["url", "title"]
        rows = numbered([{"url": "https://example.com/", "title": "t" * 300}, {"url": "", "title": ""}])
        links, skipped, notes = tool.convert(rows, fields)
        self.assertEqual(len(links[0]["title"]), tool.TITLE_MAX)
        self.assertEqual(skipped, [])
        self.assertTrue(any("shortened" in note for note in notes))

    def test_missing_url_column_is_an_error(self):
        with self.assertRaises(ValueError):
            tool.convert([], ["something", "else"])
        with self.assertRaises(ValueError):
            tool.convert([], ["url"], url_column="nope")

    def test_column_override(self):
        fields = ["Destination Page", "Code"]
        rows = numbered([{"Destination Page": "https://example.com/x", "Code": "abc"}])
        links, _, _ = tool.convert(rows, fields, url_column="destination page", slug_column="code")
        self.assertEqual(links[0]["slug"], "abc")

    def test_files_are_split_at_250_and_not_overwritten(self):
        links = [{"url": "https://example.com/%d" % n, "slug": "s%d" % n, "title": ""} for n in range(600)]
        skipped = [{"line": 9, "reason": "test", "url": "", "slug": ""}]
        with tempfile.TemporaryDirectory() as folder:
            written = tool.write_files(links, skipped, folder)
            self.assertEqual([os.path.basename(path) for path in written],
                             ["shortlink-import-001.csv", "shortlink-import-002.csv",
                              "shortlink-import-003.csv", "skipped-rows.csv"])
            with open(written[0], newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertEqual(len(rows), 250)
            self.assertEqual(list(rows[0]), ["url", "slug", "title"])
            with open(written[2], newline="", encoding="utf-8") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 100)
            with self.assertRaises(FileExistsError):
                tool.write_files(links, skipped, folder)
            tool.write_files(links, skipped, folder, force=True)

    def test_whole_run_with_semicolons_and_bom(self):
        with tempfile.TemporaryDirectory() as folder:
            source = os.path.join(folder, "export.csv")
            with open(source, "w", encoding="utf-8-sig", newline="") as handle:
                handle.write("keyword;url;title\nsale;https://example.com/sale;Big sale\n")
            out = os.path.join(folder, "out")
            quiet = io.StringIO()
            with contextlib.redirect_stdout(quiet), contextlib.redirect_stderr(quiet):
                self.assertEqual(tool.main([source, "--out", out]), 0)
                self.assertEqual(tool.main([os.path.join(folder, "missing.csv")]), 1)
                self.assertEqual(tool.main([source, "--out", out, "--encoding", "no-such-encoding", "--force"]), 1)
            with open(os.path.join(out, "shortlink-import-001.csv"), encoding="utf-8") as handle:
                self.assertEqual(handle.read(), "url,slug,title\nhttps://example.com/sale,sale,Big sale\n")


if __name__ == "__main__":
    unittest.main()
