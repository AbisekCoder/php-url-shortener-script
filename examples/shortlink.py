#!/usr/bin/env python3
"""Small client and command-line tool for the Short Link REST API (v1).

Standard library only, Python 3.9 or newer. Nothing to install.

Set two environment variables, then run a command:

    export SHORTLINK_URL='https://go.example.com'      # address of your Short Link site
    export SHORTLINK_API_KEY='sl_...'                  # Developer API > Create key

    python3 shortlink.py me
    python3 shortlink.py create https://example.com/spring-sale --slug spring-sale
    python3 shortlink.py bulk links.csv                # url, slug, title columns

Or use it from your own code:

    from shortlink import ShortLink
    link = ShortLink().create_link("https://example.com/spring-sale", slug="spring-sale")
    print(link["short_url"])

The key is read from the environment on purpose. A key typed as a command
argument ends up in shell history and in the process list.
"""
from __future__ import annotations

import argparse
import csv
import ipaddress
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Iterator

__version__ = "1.0.0"
__all__ = ["ShortLink", "ShortLinkError", "api_base", "read_links_csv"]

MAX_BULK = 50  # POST /links/bulk takes 1 to 50 links


class ShortLinkError(Exception):
    """An error answer from the API, or a problem reaching it."""

    def __init__(self, message: str, status: int = 0, code: str = "",
                 fields: dict[str, str] | None = None, retry_after: int | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.code = code
        self.fields = fields or {}
        self.retry_after = retry_after

    def __str__(self) -> str:
        text = super().__str__()
        if self.status:
            text = f"{self.status} {self.code or 'error'}: {text}"
        for name, problem in self.fields.items():
            text += f"\n  {name}: {problem}"
        return text


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect: the API key must not travel to another address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102
        return None


def _is_loopback(host: str) -> bool:
    if host == "localhost":
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


def api_base(site_url: str) -> str:
    """Turn the address of a Short Link site into the base address of its API."""
    parts = urllib.parse.urlsplit((site_url or "").strip())
    host = parts.hostname or ""
    if parts.scheme not in ("https", "http") or not host:
        raise ValueError("Give the full address of your Short Link site, for example https://go.example.com")
    if parts.username is not None or parts.password is not None:
        raise ValueError("Do not put a user name or password in the site address.")
    if parts.query or parts.fragment:
        raise ValueError("The site address must not contain ? or #.")
    if parts.scheme == "http" and not _is_loopback(host):
        raise ValueError("Use https. Plain http is accepted for localhost only, so the key is never sent unencrypted.")
    path = parts.path.rstrip("/")
    if not path.endswith("/api/v1"):
        path += "/api/v1"
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, path, "", ""))


class ShortLink:
    """Client for one Short Link site.

    Single items come back as a dict (the ``data`` part of the answer).
    Lists come back whole, as ``{"data": [...], "meta": {...}}``.
    """

    def __init__(self, site_url: str | None = None, api_key: str | None = None,
                 timeout: float = 15, max_retries: int = 2, max_wait: float = 60) -> None:
        self.base = api_base(site_url or os.environ.get("SHORTLINK_URL", ""))
        self._key = api_key or os.environ.get("SHORTLINK_API_KEY", "")
        if not self._key:
            raise ValueError("No API key. Set SHORTLINK_API_KEY (create a key under Developer API in your site).")
        self.timeout = timeout
        self.max_retries = max_retries
        self.max_wait = max_wait
        self.rate_limit: dict[str, int] = {}
        self._opener = urllib.request.build_opener(_NoRedirect)

    def __repr__(self) -> str:  # never show the key
        return f"ShortLink({self.base!r})"

    # -- transport ---------------------------------------------------------

    def request(self, method: str, path: str, params: dict[str, Any] | None = None,
                body: Any = None, raw: bool = False) -> Any:
        url = self.base + path
        clean = {k: v for k, v in (params or {}).items() if v is not None}
        if clean:
            url += "?" + urllib.parse.urlencode(clean)
        headers = {
            "X-API-Key": self._key,  # works even where hosting strips the Authorization header
            "Accept": "application/json",
            "User-Agent": f"shortlink-python-example/{__version__}",
        }
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"

        attempt = 0
        while True:
            req = urllib.request.Request(url, data=data, headers=headers, method=method)
            try:
                with self._opener.open(req, timeout=self.timeout) as resp:
                    self._note_limits(resp.headers)
                    payload = resp.read()
                    if raw:
                        return payload
                    if resp.status == 204 or not payload:
                        return None
                    try:
                        return json.loads(payload)
                    except ValueError:
                        raise ShortLinkError("The answer was not JSON. Check the site address.",
                                             status=resp.status) from None
            except urllib.error.HTTPError as err:
                self._note_limits(err.headers)
                error = self._to_error(err)
                # 429 means the request was refused before it did anything, so it is safe to send again.
                # Nothing else is retried: a repeated POST could create the same link twice.
                if err.code == 429 and attempt < self.max_retries:
                    attempt += 1
                    wait = error.retry_after if error.retry_after is not None else 1
                    time.sleep(max(0.0, min(float(wait), self.max_wait)))
                    continue
                raise error from None
            except urllib.error.URLError as err:
                raise ShortLinkError(f"Could not reach {self.base}: {err.reason}") from None
            except OSError as err:  # timeouts while reading, connection resets
                raise ShortLinkError(f"Could not reach {self.base}: {err}") from None

    def _note_limits(self, headers: Any) -> None:
        for name in ("Limit", "Remaining", "Reset"):
            value = headers.get("X-RateLimit-" + name) if headers else None
            if value is not None and str(value).isdigit():
                self.rate_limit[name.lower()] = int(value)

    @staticmethod
    def _to_error(err: urllib.error.HTTPError) -> ShortLinkError:
        retry_after = None
        value = err.headers.get("Retry-After") if err.headers else None
        if value is not None and str(value).isdigit():
            retry_after = int(value)
        if 300 <= err.code < 400:
            return ShortLinkError(
                "The site answered with a redirect, which is not followed so the key is not passed on. "
                "Check the site address (https, www, folder).", status=err.code, code="redirect")
        try:
            answer = json.loads(err.read() or b"{}")
        except (ValueError, OSError):
            answer = {}
        finally:
            err.close()
        if not isinstance(answer, dict):
            answer = {}
        fields = answer.get("fields")
        return ShortLinkError(str(answer.get("message") or err.reason or "Request failed"), status=err.code,
                              code=str(answer.get("error") or ""),
                              fields=fields if isinstance(fields, dict) else None,
                              retry_after=retry_after)

    # -- account -----------------------------------------------------------

    def me(self) -> dict:
        return self.request("GET", "/me")["data"]

    def domains(self) -> list:
        return self.request("GET", "/domains")["data"]

    # -- links -------------------------------------------------------------

    def links(self, **filters: Any) -> dict:
        """Filters: q, campaign_id, domain_id, archived (no|yes|all), sort (newest|oldest|clicks), page, per_page."""
        return self.request("GET", "/links", params=filters)

    def iter_links(self, **filters: Any) -> Iterator[dict]:
        """Walk through every page of the link list."""
        page = 1
        filters.setdefault("per_page", 100)
        while True:
            answer = self.links(page=page, **filters)
            yield from answer["data"]
            if page >= answer["meta"]["pages"]:
                return
            page += 1

    def create_link(self, url: str, **fields: Any) -> dict:
        """Only url is required. Other fields: slug, title, domain_id, campaign_id, expires_at, password ..."""
        return self.request("POST", "/links", body={"url": url, **fields})["data"]

    def bulk_create(self, links: list[dict]) -> dict:
        """Create 1 to 50 links in one request. Good items are saved even when others fail."""
        if not 1 <= len(links) <= MAX_BULK:
            raise ValueError(f"Send from 1 to {MAX_BULK} links at a time.")
        return self.request("POST", "/links/bulk", body={"links": links})

    def lookup(self, short: str) -> dict:
        """Find a link by its full short address or only its ending."""
        return self.request("GET", "/links/lookup", params={"short": short})["data"]

    def get_link(self, link_id: int) -> dict:
        return self.request("GET", f"/links/{int(link_id)}")["data"]

    def update_link(self, link_id: int, **changes: Any) -> dict:
        """Send only the fields to change. None clears a field."""
        return self.request("PATCH", f"/links/{int(link_id)}", body=changes)["data"]

    def delete_link(self, link_id: int) -> None:
        """Removes the link and its clicks for good."""
        self.request("DELETE", f"/links/{int(link_id)}")

    def stats(self, link_id: int, date_from: str | None = None, date_to: str | None = None) -> dict:
        """Clicks of a link. Dates are YYYY-MM-DD in UTC; the default is the last 30 days."""
        return self.request("GET", f"/links/{int(link_id)}/stats",
                            params={"from": date_from, "to": date_to})["data"]

    def qr(self, link_id: int, **options: Any) -> bytes:
        """The QR code image itself. Options: format (svg|png), size, fg, bg, shape, eye, margin, level."""
        return self.request("GET", f"/links/{int(link_id)}/qr", params=options, raw=True)

    # -- campaigns and bio pages -------------------------------------------

    def campaigns(self, **paging: Any) -> dict:
        return self.request("GET", "/campaigns", params=paging)

    def create_campaign(self, name: str, color: str | None = None) -> dict:
        body = {"name": name}
        if color:
            body["color"] = color
        return self.request("POST", "/campaigns", body=body)["data"]

    def update_campaign(self, campaign_id: int, **changes: Any) -> dict:
        return self.request("PATCH", f"/campaigns/{int(campaign_id)}", body=changes)["data"]

    def delete_campaign(self, campaign_id: int) -> None:
        """Its links stay in your account."""
        self.request("DELETE", f"/campaigns/{int(campaign_id)}")

    def bio_pages(self, **paging: Any) -> dict:
        return self.request("GET", "/bio", params=paging)

    def bio_stats(self, bio_id: int, date_from: str | None = None, date_to: str | None = None) -> dict:
        return self.request("GET", f"/bio/{int(bio_id)}/stats",
                            params={"from": date_from, "to": date_to})["data"]


# -- command line ------------------------------------------------------------

def read_links_csv(path: str) -> list[tuple[int, dict]]:
    """Read url, slug and title columns. Returns (line number, link) pairs."""
    rows: list[tuple[int, dict]] = []
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        names = {(name or "").strip().lower(): name for name in (reader.fieldnames or [])}

        def pick(*options: str) -> str | None:
            return next((names[o] for o in options if o in names), None)

        url_col = pick("url", "long_url")
        if not url_col:
            raise ValueError("The first line must name the columns, and one of them must be url.")
        slug_col = pick("slug", "alias", "ending")
        title_col = pick("title", "name")
        for row in reader:
            url = (row.get(url_col) or "").strip()
            if not url:
                continue
            link = {"url": url}
            slug = (row.get(slug_col) or "").strip() if slug_col else ""
            title = (row.get(title_col) or "").strip() if title_col else ""
            if slug:
                link["slug"] = slug
            if title:
                link["title"] = title
            rows.append((reader.line_num, link))
    return rows


def _print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, ensure_ascii=False))


def _cmd_bulk(client: ShortLink | None, args: argparse.Namespace) -> int:
    rows = read_links_csv(args.file)
    if not rows:
        print("No links found in the file.", file=sys.stderr)
        return 1
    extra = {}
    if args.domain_id is not None:
        extra["domain_id"] = args.domain_id
    if args.campaign_id is not None:
        extra["campaign_id"] = args.campaign_id
    if args.dry_run or client is None:
        for line, link in rows:
            print(f"line {line}: would create {json.dumps({**link, **extra}, ensure_ascii=False)}")
        print(f"{len(rows)} links in {-(-len(rows) // MAX_BULK)} request(s). Nothing was sent.")
        return 0
    created = failed = 0
    for start in range(0, len(rows), MAX_BULK):
        batch = rows[start:start + MAX_BULK]
        answer = client.bulk_create([{**link, **extra} for _, link in batch])
        for result in answer["data"]:
            line, link = batch[result["index"]]
            if result.get("status") == 201 and result.get("link"):
                created += 1
                print(f"line {line}: {result['link']['short_url']} -> {link['url']}")
            else:
                failed += 1
                error = result.get("error") or {}
                detail = "; ".join(f"{k}: {v}" for k, v in (error.get("fields") or {}).items())
                print(f"line {line}: FAILED {error.get('message', result.get('status'))}"
                      + (f" ({detail})" if detail else ""), file=sys.stderr)
    print(f"Created {created}, failed {failed}.")
    return 0 if failed == 0 else 2


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Command-line client for the Short Link REST API. "
                    "Reads SHORTLINK_URL and SHORTLINK_API_KEY from the environment.")
    parser.add_argument("--site", help="address of your Short Link site (default: $SHORTLINK_URL)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("me", help="show your plan, usage and the key in use")
    sub.add_parser("domains", help="list the domains you can use")

    p = sub.add_parser("create", help="create one short link")
    p.add_argument("url")
    p.add_argument("--slug", help="ending after the slash; random when left out")
    p.add_argument("--title")
    p.add_argument("--domain-id", type=int)
    p.add_argument("--campaign-id", type=int)
    p.add_argument("--expires-at", help="UTC time such as 2027-01-31T18:00:00Z")
    p.add_argument("--json", action="store_true", help="print the whole link, not only the short address")

    p = sub.add_parser("list", help="list links, newest first")
    p.add_argument("--q", help="text in the title, the ending or the destination")
    p.add_argument("--sort", choices=["newest", "oldest", "clicks"])
    p.add_argument("--page", type=int)
    p.add_argument("--per-page", type=int)

    p = sub.add_parser("lookup", help="find a link by its short address or ending")
    p.add_argument("short")

    p = sub.add_parser("stats", help="clicks of one link")
    p.add_argument("id", type=int)
    p.add_argument("--from", dest="date_from", metavar="YYYY-MM-DD")
    p.add_argument("--to", dest="date_to", metavar="YYYY-MM-DD")

    p = sub.add_parser("qr", help="save the QR code of a link")
    p.add_argument("id", type=int)
    p.add_argument("out", help="file to write, for example sale.svg")
    p.add_argument("--format", choices=["svg", "png"])
    p.add_argument("--size", type=int, help="width in pixels for PNG, 100 to 2000")

    p = sub.add_parser("bulk", help="create many links from a CSV file with url, slug and title columns")
    p.add_argument("file")
    p.add_argument("--domain-id", type=int)
    p.add_argument("--campaign-id", type=int)
    p.add_argument("--dry-run", action="store_true", help="show what would be sent without sending it")

    args = parser.parse_args(argv)
    try:
        if args.command == "bulk" and args.dry_run:
            return _cmd_bulk(None, args)
        client = ShortLink(site_url=args.site)
        if args.command == "me":
            _print_json(client.me())
        elif args.command == "domains":
            _print_json(client.domains())
        elif args.command == "create":
            fields = {"slug": args.slug, "title": args.title, "domain_id": args.domain_id,
                      "campaign_id": args.campaign_id, "expires_at": args.expires_at}
            link = client.create_link(args.url, **{k: v for k, v in fields.items() if v is not None})
            if args.json:
                _print_json(link)
            else:
                print(link["short_url"])
        elif args.command == "list":
            _print_json(client.links(q=args.q, sort=args.sort, page=args.page, per_page=args.per_page))
        elif args.command == "lookup":
            _print_json(client.lookup(args.short))
        elif args.command == "stats":
            _print_json(client.stats(args.id, args.date_from, args.date_to))
        elif args.command == "qr":
            image = client.qr(args.id, format=args.format, size=args.size)
            with open(args.out, "xb") as handle:  # "x": never overwrite an existing file
                handle.write(image)
            print(f"Saved {len(image)} bytes to {args.out}")
        elif args.command == "bulk":
            return _cmd_bulk(client, args)
        return 0
    except FileExistsError as err:
        print(f"{err.filename} already exists. Choose another file name.", file=sys.stderr)
    except (ShortLinkError, ValueError, OSError) as err:
        print(f"Error: {err}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
