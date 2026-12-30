#!/usr/bin/env python3
"""Turn a link export from Bitly, YOURLS or another shortener into CSV files
that Short Link can import.

Short Link's import ("Links" > "Many at once") reads the columns url, slug and
title, and takes up to 250 links per file. This tool finds the matching columns
in your export, checks every row, and writes files of at most 250 links each:

    python3 convert_links_csv.py export.csv --out converted/

    converted/shortlink-import-001.csv
    converted/shortlink-import-002.csv
    converted/skipped-rows.csv          (only when rows were left out, with the reason)

Runs on your computer and never contacts a server. Python 3.8 or newer.
Only the url, slug and title columns are written; everything else in the
export (IP addresses, click counts, dates) is left behind.
"""
import argparse
import csv
import os
import re
import sys
from urllib.parse import urlsplit

MAX_ROWS = 250   # links per import file
TITLE_MAX = 190  # longest title Short Link keeps
SLUG_RE = re.compile(r"^[A-Za-z0-9_-]{2,60}$")  # letters, numbers, hyphens, underscores; 2 to 60

URL_NAMES = ("url", "long_url", "long url", "longurl", "destination", "destination_url",
             "destination url", "original_url", "original url", "target", "target_url")
SLUG_NAMES = ("slug", "alias", "ending", "keyword", "back_half", "back half", "custom_alias",
              "short_code", "shortcode", "code")
SHORT_URL_NAMES = ("short_url", "short url", "shorturl", "short_link", "short link", "link",
                   "bitlink", "bitly_link")
TITLE_NAMES = ("title", "name", "link_title", "link title")


def find_column(fieldnames, wanted, override=None):
    """Return the real name of the first matching column, ignoring case and spaces."""
    by_lower = {(name or "").strip().lower(): name for name in fieldnames}
    if override:
        key = override.strip().lower()
        if key not in by_lower:
            raise ValueError("There is no column named %r. Columns: %s" % (override, ", ".join(fieldnames)))
        return by_lower[key]
    for option in wanted:
        if option in by_lower:
            return by_lower[option]
    return None


def slug_from_short_url(value):
    """'https://bit.ly/3abcXYZ' -> '3abcXYZ'."""
    value = (value or "").strip()
    if not value:
        return ""
    if "://" not in value:
        value = "https://" + value
    segments = [part for part in urlsplit(value).path.split("/") if part]
    return segments[-1] if segments else ""


def check_url(url):
    """Return a reason the address cannot be used, or None when it is fine."""
    if not url:
        return "no destination address"
    try:
        parts = urlsplit(url)
    except ValueError:
        return "destination address cannot be read"
    if parts.scheme.lower() not in ("http", "https") or not parts.hostname:
        return "destination must start with http:// or https://"
    if any(ch.isspace() for ch in url):
        return "destination address contains a space"
    return None


def convert(rows, fieldnames, url_column=None, slug_column=None, title_column=None,
            short_url_column=None, random_endings=False):
    """Check every row and sort it into good links and skipped rows.

    rows: iterable of (line number, dict) pairs.
    Returns (links, skipped, notes). links are dicts with url, slug, title.
    skipped are dicts with line, reason, url, slug.
    """
    fieldnames = list(fieldnames or [])
    url_col = find_column(fieldnames, URL_NAMES, url_column)
    if not url_col:
        raise ValueError("Could not find the column with the long address. "
                         "Name it with --url-column. Columns: " + ", ".join(fieldnames))
    slug_col = find_column(fieldnames, SLUG_NAMES, slug_column)
    short_col = None
    if not slug_col or short_url_column:
        short_col = find_column(fieldnames, SHORT_URL_NAMES, short_url_column)
        if short_col == url_col:
            short_col = None
    if short_url_column:
        slug_col = None
    title_col = find_column(fieldnames, TITLE_NAMES, title_column)

    links, skipped, seen = [], [], set()
    shortened_titles = 0
    for line, row in rows:
        url = (row.get(url_col) or "").strip()
        if slug_col:
            slug = (row.get(slug_col) or "").strip()
        elif short_col:
            slug = slug_from_short_url(row.get(short_col))
        else:
            slug = ""
        title = " ".join((row.get(title_col) or "").split()) if title_col else ""
        if not url and not slug and not title:
            continue  # empty line

        reason = check_url(url)
        if not reason and slug and not SLUG_RE.match(slug):
            if random_endings:
                slug = ""
            elif len(slug) < 2:
                reason = "ending is shorter than 2 characters"
            elif len(slug) > 60:
                reason = "ending is longer than 60 characters"
            else:
                reason = "ending has characters other than letters, numbers, - and _"
        if not reason and slug:
            if slug in seen:
                reason = "ending appears more than once in the file"
            else:
                seen.add(slug)
        if reason:
            skipped.append({"line": line, "reason": reason, "url": url, "slug": slug})
            continue
        if len(title) > TITLE_MAX:
            title = title[:TITLE_MAX].rstrip()
            shortened_titles += 1
        links.append({"url": url, "slug": slug, "title": title})

    notes = ["long address: column %r" % url_col]
    if slug_col:
        notes.append("ending: column %r" % slug_col)
    elif short_col:
        notes.append("ending: last part of column %r" % short_col)
    else:
        notes.append("ending: none found, Short Link will pick random endings")
    if title_col:
        notes.append("title: column %r" % title_col)
    if shortened_titles:
        notes.append("%d title(s) shortened to %d characters" % (shortened_titles, TITLE_MAX))
    return links, skipped, notes


def read_export(path, encoding="utf-8-sig"):
    """Read a CSV export. Returns (fieldnames, [(line number, row), ...])."""
    with open(path, newline="", encoding=encoding) as handle:
        sample = handle.read(8192)
        handle.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
        except csv.Error:
            dialect = csv.excel
        reader = csv.DictReader(handle, dialect=dialect)
        rows = [(reader.line_num, row) for row in reader]
        return list(reader.fieldnames or []), rows


def write_files(links, skipped, out_dir, force=False):
    """Write the import files and, if needed, skipped-rows.csv. Returns the paths written."""
    os.makedirs(out_dir, exist_ok=True)
    plan = []
    for number, start in enumerate(range(0, len(links), MAX_ROWS), start=1):
        plan.append((os.path.join(out_dir, "shortlink-import-%03d.csv" % number),
                     ["url", "slug", "title"], links[start:start + MAX_ROWS]))
    if skipped:
        plan.append((os.path.join(out_dir, "skipped-rows.csv"), ["line", "reason", "url", "slug"], skipped))
    if not force:
        existing = [path for path, _, _ in plan if os.path.exists(path)]
        if existing:
            raise FileExistsError("Already there: %s. Choose another --out folder or add --force."
                                  % ", ".join(existing))
    for path, columns, items in plan:
        with open(path, "w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(items)
    return [path for path, _, _ in plan]


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Convert a link export (Bitly, YOURLS, any CSV) into Short Link import files "
                    "of up to %d links each. No network access." % MAX_ROWS)
    parser.add_argument("export", help="CSV file exported from your old shortener")
    parser.add_argument("--out", default="shortlink-import", help="folder for the new files (default: shortlink-import)")
    parser.add_argument("--url-column", help="name of the column with the long address")
    parser.add_argument("--slug-column", help="name of the column with the ending, for example keyword")
    parser.add_argument("--short-url-column", help="take the ending from the last part of this short-address column")
    parser.add_argument("--title-column", help="name of the column with the title")
    parser.add_argument("--random-endings", action="store_true",
                        help="keep rows whose ending Short Link would refuse, and let it pick a random ending")
    parser.add_argument("--encoding", default="utf-8-sig",
                        help="text encoding of the export (default: utf-8-sig; try cp1252 for old Excel files)")
    parser.add_argument("--force", action="store_true", help="overwrite files from an earlier run")
    args = parser.parse_args(argv)
    try:
        fieldnames, rows = read_export(args.export, args.encoding)
        if not fieldnames:
            raise ValueError("The file is empty. The first line must hold the column names.")
        links, skipped, notes = convert(rows, fieldnames, args.url_column, args.slug_column,
                                        args.title_column, args.short_url_column, args.random_endings)
        written = write_files(links, skipped, args.out, args.force)
    except (OSError, ValueError, LookupError, csv.Error) as err:
        print("Error: %s" % err, file=sys.stderr)
        return 1
    for note in notes:
        print(note)
    print("%d link(s) ready, %d row(s) skipped." % (len(links), len(skipped)))
    for path in written:
        print("  " + path)
    if skipped:
        print("Open skipped-rows.csv to see why each row was left out.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
