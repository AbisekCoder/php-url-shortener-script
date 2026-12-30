#!/usr/bin/env python3
"""Add UTM campaign tags to a destination address before you shorten it.

Runs on your computer and never contacts a server. Python 3.8 or newer.

    python3 campaign_url.py 'https://example.com/product?color=blue' \\
        --source newsletter --medium email --campaign launch

prints

    https://example.com/product?color=blue&utm_source=newsletter&utm_medium=email&utm_campaign=launch

Existing utm_ values with the same name are replaced, other query values and
the #fragment are kept.
"""
import argparse
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit


def campaign_url(url, source, medium, campaign, content=None, term=None):
    """Return url with utm_source, utm_medium, utm_campaign and optional utm_content / utm_term."""
    parts = urlsplit(url)
    if parts.scheme.lower() not in ("https", "http") or not parts.hostname:
        raise ValueError("Use an absolute HTTP or HTTPS destination URL.")
    if parts.username is not None or parts.password is not None:
        raise ValueError("Do not include credentials in the URL.")
    values = {"utm_source": source, "utm_medium": medium, "utm_campaign": campaign}
    if content is not None:
        values["utm_content"] = content
    if term is not None:
        values["utm_term"] = term
    if any(not value.strip() for value in values.values()):
        raise ValueError("Campaign parameters cannot be empty.")
    existing = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
                if key not in values]
    query = urlencode(existing + list(values.items()))
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def main():
    parser = argparse.ArgumentParser(
        description="Add UTM campaign tags to a destination URL. No network access.")
    parser.add_argument("url", help="destination address, for example https://example.com/sale")
    for field in ("source", "medium", "campaign"):
        parser.add_argument("--" + field, required=True, help="utm_" + field)
    parser.add_argument("--content", help="utm_content, to tell two ads or placements apart")
    parser.add_argument("--term", help="utm_term, usually the paid search keyword")
    args = parser.parse_args()
    try:
        print(campaign_url(args.url, args.source, args.medium, args.campaign, args.content, args.term))
    except ValueError as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
