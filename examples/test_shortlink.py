"""Tests for the example clients. They talk to a small fake API on localhost,
so no Short Link site and no real key are needed.

    python3 -m unittest discover -s examples -v

The PHP and Node.js tests are skipped when php or node is not installed.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
PHP_DIR = os.path.join(os.path.dirname(HERE), "php-client")
sys.path.insert(0, HERE)
import shortlink  # noqa: E402

KEY = "sl_test_key"


class FakeApi(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep test output quiet
        pass

    def _send(self, status, payload=None, headers=None, raw=None, content_type="application/json"):
        body = raw if raw is not None else (json.dumps(payload).encode() if payload is not None else b"")
        self.send_response(status)
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        if body:
            self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _handle(self):
        state = self.server.state
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b""
        parts = urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(parts.query).items()}
        state["requests"].append({
            "method": self.command, "path": parts.path, "query": query,
            "key": self.headers.get("X-API-Key"), "type": self.headers.get("Content-Type"),
            "body": json.loads(raw) if raw else None,
        })
        path = parts.path
        if path == "/moved/api/v1/me":
            return self._send(302, headers={"Location": "/stolen"})
        if path == "/stolen":
            state["stolen"] = True
            return self._send(200, {"data": {}})
        if path == "/html/api/v1/me":
            return self._send(200, raw=b"<html>not the api</html>", content_type="text/html")
        if self.headers.get("X-API-Key") != KEY:
            return self._send(401, {"error": "unauthorized", "message": "Key missing or wrong.", "fields": {}})
        limits = {"X-RateLimit-Limit": "60", "X-RateLimit-Remaining": "59", "X-RateLimit-Reset": "30"}
        host = "http://%s:%d" % self.server.server_address
        body = state["requests"][-1]["body"] or {}

        if (self.command, path) == ("GET", "/api/v1/me"):
            return self._send(200, {"data": {"id": 1, "name": "Test"}}, limits)
        if (self.command, path) == ("POST", "/api/v1/links"):
            if state["throttle"] > 0:
                state["throttle"] -= 1
                return self._send(429, {"error": "rate_limited", "message": "Slow down.", "fields": {}},
                                  {"Retry-After": "0"})
            if body.get("slug") == "taken":
                return self._send(422, {"error": "validation", "message": "Check the fields.",
                                        "fields": {"slug": "This ending is taken."}})
            slug = body.get("slug") or "r4nd0m"
            return self._send(201, {"data": {"id": 7, "short_url": "%s/%s" % (host, slug), "url": body["url"],
                                             "slug": slug, "title": body.get("title")}}, limits)
        if (self.command, path) == ("POST", "/api/v1/links/bulk"):
            results = []
            for index, item in enumerate(body["links"]):
                if item.get("slug") == "taken":
                    results.append({"index": index, "status": 422, "link": None,
                                    "error": {"error": "validation", "message": "Check the fields.",
                                              "fields": {"slug": "This ending is taken."}}})
                else:
                    results.append({"index": index, "status": 201, "error": None,
                                    "link": {"id": 100 + index, "short_url": "%s/b%d" % (host, index),
                                             "url": item["url"]}})
            failed = sum(1 for result in results if result["status"] != 201)
            return self._send(200, {"data": results, "meta": {"created": len(results) - failed, "failed": failed}})
        if (self.command, path) == ("GET", "/api/v1/links"):
            page = int(query.get("page", "1"))
            return self._send(200, {"data": [{"id": page, "short_url": "%s/p%d" % (host, page)}],
                                    "meta": {"page": page, "per_page": 1, "total": 3, "pages": 3}})
        if (self.command, path) == ("GET", "/api/v1/links/lookup"):
            return self._send(200, {"data": {"id": 7, "slug": query.get("short")}})
        if (self.command, path) == ("GET", "/api/v1/links/7"):
            return self._send(200, {"data": {"id": 7, "short_url": "%s/r4nd0m" % host}})
        if (self.command, path) == ("GET", "/api/v1/links/7/stats"):
            return self._send(200, {"data": {"clicks": 12, "from": query.get("from"), "to": query.get("to")}})
        if (self.command, path) == ("GET", "/api/v1/links/7/qr"):
            return self._send(200, raw=b"<svg></svg>", content_type="image/svg+xml")
        if (self.command, path) == ("PATCH", "/api/v1/links/7"):
            return self._send(200, {"data": dict(body, id=7)})
        if (self.command, path) == ("DELETE", "/api/v1/links/7"):
            return self._send(204)
        return self._send(404, {"error": "not_found", "message": "No such address.", "fields": {}})

    do_GET = do_POST = do_PATCH = do_DELETE = _handle


class ClientTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), FakeApi)
        cls.server.state = {"requests": [], "throttle": 0, "stolen": False}
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.site = "http://127.0.0.1:%d" % cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.state = self.server.state
        self.state.update(requests=[], throttle=0, stolen=False)

    def run_tool(self, command, cwd=HERE):
        env = {"PATH": os.environ.get("PATH", ""), "SHORTLINK_URL": self.site, "SHORTLINK_API_KEY": KEY}
        for name in ("SYSTEMROOT", "HOME"):
            if name in os.environ:
                env[name] = os.environ[name]
        return subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=60)


class PythonClientTests(ClientTestCase):
    def client(self, **options):
        return shortlink.ShortLink(self.site, KEY, **options)

    def test_site_address_rules(self):
        self.assertEqual(shortlink.api_base("https://go.example.com/"), "https://go.example.com/api/v1")
        self.assertEqual(shortlink.api_base("https://example.com/go/api/v1/"), "https://example.com/go/api/v1")
        self.assertEqual(shortlink.api_base("http://[::1]:8080"), "http://[::1]:8080/api/v1")
        for bad in ("http://go.example.com", "ftp://go.example.com", "go.example.com", "",
                    "https://user:pass@go.example.com", "https://go.example.com/?a=1",
                    "http://127.0.0.1.example.com"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                shortlink.api_base(bad)

    def test_key_is_required_and_never_shown(self):
        with self.assertRaises(ValueError):
            shortlink.ShortLink(self.site, "")
        self.assertNotIn(KEY, repr(self.client()))

    def test_create_sends_key_and_json(self):
        link = self.client().create_link("https://example.com/spring-sale", slug="spring-sale", title="Spring sale")
        sent = self.state["requests"][-1]
        self.assertEqual(link["short_url"], self.site + "/spring-sale")
        self.assertEqual(sent["key"], KEY)
        self.assertEqual(sent["type"], "application/json")
        self.assertEqual(sent["body"], {"url": "https://example.com/spring-sale", "slug": "spring-sale",
                                        "title": "Spring sale"})

    def test_rate_limit_headers_are_kept(self):
        client = self.client()
        client.me()
        self.assertEqual(client.rate_limit, {"limit": 60, "remaining": 59, "reset": 30})

    def test_validation_error_names_the_field(self):
        with self.assertRaises(shortlink.ShortLinkError) as caught:
            self.client().create_link("https://example.com/", slug="taken")
        self.assertEqual(caught.exception.status, 422)
        self.assertEqual(caught.exception.code, "validation")
        self.assertIn("slug", caught.exception.fields)
        self.assertNotIn(KEY, str(caught.exception))

    def test_wrong_key(self):
        with self.assertRaises(shortlink.ShortLinkError) as caught:
            shortlink.ShortLink(self.site, "sl_wrong").me()
        self.assertEqual(caught.exception.status, 401)

    def test_429_waits_and_tries_again(self):
        self.state["throttle"] = 2
        link = self.client().create_link("https://example.com/")
        self.assertEqual(link["id"], 7)
        self.assertEqual(len(self.state["requests"]), 3)

    def test_429_gives_up_after_max_retries(self):
        self.state["throttle"] = 5
        with self.assertRaises(shortlink.ShortLinkError) as caught:
            self.client(max_retries=1).create_link("https://example.com/")
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(caught.exception.retry_after, 0)
        self.assertEqual(len(self.state["requests"]), 2)

    def test_redirect_is_not_followed(self):
        with self.assertRaises(shortlink.ShortLinkError) as caught:
            shortlink.ShortLink(self.site + "/moved", KEY).me()
        self.assertEqual(caught.exception.code, "redirect")
        self.assertFalse(self.state["stolen"])
        self.assertEqual(len(self.state["requests"]), 1)

    def test_answer_that_is_not_json(self):
        with self.assertRaises(shortlink.ShortLinkError):
            shortlink.ShortLink(self.site + "/html", KEY).me()

    def test_unreachable_site(self):
        with self.assertRaises(shortlink.ShortLinkError):
            shortlink.ShortLink("http://127.0.0.1:9", KEY, timeout=3).me()

    def test_lists_pages_and_other_calls(self):
        client = self.client()
        self.assertEqual([link["id"] for link in client.iter_links(per_page=1)], [1, 2, 3])
        self.assertEqual(client.lookup("spring-sale")["slug"], "spring-sale")
        stats = client.stats(7, "2027-01-01", "2027-01-31")
        self.assertEqual((stats["from"], stats["to"]), ("2027-01-01", "2027-01-31"))
        self.assertEqual(client.qr(7, format="svg"), b"<svg></svg>")
        self.assertEqual(client.update_link(7, title=None), {"title": None, "id": 7})
        self.assertIsNone(client.delete_link(7))
        with self.assertRaises(shortlink.ShortLinkError) as caught:
            client.get_link(999)
        self.assertEqual(caught.exception.status, 404)

    def test_bulk_limits(self):
        client = self.client()
        with self.assertRaises(ValueError):
            client.bulk_create([])
        with self.assertRaises(ValueError):
            client.bulk_create([{"url": "https://example.com/"}] * 51)

    def test_bulk_command_sends_batches_of_50(self):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "links.csv")
            with open(path, "w", encoding="utf-8", newline="") as handle:
                handle.write("url,slug,title\n")
                for number in range(119):
                    handle.write("https://example.com/%d,s%d,Title %d\n" % (number, number, number))
                handle.write("https://example.com/x,taken,\n")
            self.assertEqual(len(shortlink.read_links_csv(path)), 120)
            done = self.run_tool([sys.executable, "shortlink.py", "bulk", path])
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertIn("Created 119, failed 1.", done.stdout)
            self.assertIn("line 121: FAILED", done.stderr)
            sizes = [len(request["body"]["links"]) for request in self.state["requests"]]
            self.assertEqual(sizes, [50, 50, 20])
            self.state["requests"].clear()
            dry = self.run_tool([sys.executable, "shortlink.py", "bulk", path, "--dry-run"])
            self.assertEqual(dry.returncode, 0, dry.stderr)
            self.assertEqual(self.state["requests"], [])

    def test_create_command_prints_the_short_address(self):
        done = self.run_tool([sys.executable, "shortlink.py", "create", "https://example.com/a", "--slug", "abc"])
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), self.site + "/abc")


@unittest.skipUnless(shutil.which("php") and os.path.isdir(PHP_DIR), "php is not installed")
class PhpClientTests(ClientTestCase):
    def test_create_link(self):
        done = self.run_tool(["php", "create-link.php", "https://example.com/spring-sale", "spring-sale", "Spring sale"], cwd=PHP_DIR)
        self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
        self.assertEqual(done.stdout.strip(), self.site + "/spring-sale")
        sent = self.state["requests"][-1]
        self.assertEqual(sent["key"], KEY)
        self.assertEqual(sent["body"], {"url": "https://example.com/spring-sale", "slug": "spring-sale",
                                        "title": "Spring sale"})

    def test_validation_error(self):
        done = self.run_tool(["php", "create-link.php", "https://example.com/", "taken"], cwd=PHP_DIR)
        self.assertEqual(done.returncode, 1)
        self.assertIn("422", done.stderr)
        self.assertIn("slug", done.stderr)
        self.assertNotIn(KEY, done.stderr + done.stdout)

    def test_429_and_redirect_and_address_rules(self):
        script = (
            "require 'ShortLink.php';"
            "$c = new ShortLink(getenv('SHORTLINK_URL'), getenv('SHORTLINK_API_KEY'));"
            "echo $c->createLink('https://example.com/')['id'], ' ', $c->rateLimit['limit'], ' ';"
            "try { (new ShortLink(getenv('SHORTLINK_URL') . '/moved', 'k'))->me(); echo 'followed'; }"
            "catch (ShortLinkException $e) { echo $e->errorCode, ' '; }"
            "foreach (['http://go.example.com', 'https://u:p@go.example.com', 'go.example.com'] as $bad) {"
            "  try { ShortLink::apiBase($bad); echo 'accepted'; } catch (ShortLinkException $e) { echo 'refused '; } }"
            "echo ShortLink::apiBase('https://Example.com/go/');"
        )
        self.state["throttle"] = 1
        done = self.run_tool(["php", "-r", script], cwd=PHP_DIR)
        self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
        self.assertEqual(done.stdout, "7 60 redirect refused refused refused https://example.com/go/api/v1")
        self.assertFalse(self.state["stolen"])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class NodeClientTests(ClientTestCase):
    def test_create_link(self):
        done = self.run_tool(["node", "shortlink.mjs", "create", "https://example.com/spring-sale",
                              "--slug", "spring-sale", "--title", "Spring sale"])
        self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
        self.assertEqual(done.stdout.strip(), self.site + "/spring-sale")
        sent = self.state["requests"][-1]
        self.assertEqual(sent["key"], KEY)
        self.assertEqual(sent["body"], {"url": "https://example.com/spring-sale", "slug": "spring-sale",
                                        "title": "Spring sale"})

    def test_validation_error(self):
        done = self.run_tool(["node", "shortlink.mjs", "create", "https://example.com/", "--slug", "taken"])
        self.assertEqual(done.returncode, 1)
        self.assertIn("422", done.stderr)
        self.assertIn("slug", done.stderr)
        self.assertNotIn(KEY, done.stderr + done.stdout)

    def test_429_and_redirect_and_address_rules(self):
        script = (
            "import { ShortLink, apiBase } from './shortlink.mjs';"
            "const c = new ShortLink();"
            "const link = await c.createLink('https://example.com/');"
            "let out = link.id + ' ' + c.rateLimit.limit + ' ';"
            "try { await new ShortLink({ site: process.env.SHORTLINK_URL + '/moved', apiKey: 'k' }).me(); out += 'followed'; }"
            "catch (e) { out += e.code + ' '; }"
            "for (const bad of ['http://go.example.com', 'https://u:p@go.example.com', 'go.example.com']) {"
            "  try { apiBase(bad); out += 'accepted'; } catch { out += 'refused '; } }"
            "out += apiBase('https://Example.com/go/');"
            "out += ' ' + JSON.stringify(c).includes(process.env.SHORTLINK_API_KEY);"
            "console.log(out);"
        )
        self.state["throttle"] = 1
        done = self.run_tool(["node", "--input-type=module", "-e", script])
        self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
        self.assertEqual(done.stdout.strip(),
                         "7 60 redirect refused refused refused https://example.com/go/api/v1 false")
        self.assertFalse(self.state["stolen"])


@unittest.skipUnless(shutil.which("bash") and shutil.which("curl") and os.name != "nt", "bash or curl is not installed")
class CurlQuickstartTests(ClientTestCase):
    def test_quickstart_runs_and_sends_the_key_in_a_header(self):
        with tempfile.TemporaryDirectory() as folder:
            done = self.run_tool(["bash", os.path.join(HERE, "quickstart.sh")], cwd=folder)
            self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
            with open(os.path.join(folder, "shortlink-7.png"), "rb") as handle:
                self.assertEqual(handle.read(), b"<svg></svg>")
        self.assertTrue(all(request["key"] == KEY for request in self.state["requests"]))
        self.assertEqual(len(self.state["requests"]), 6)
        self.assertNotIn(KEY, done.stdout + done.stderr)

    def test_plain_http_address_is_refused(self):
        env = {"PATH": os.environ.get("PATH", ""), "SHORTLINK_URL": "http://go.example.com", "SHORTLINK_API_KEY": KEY}
        done = subprocess.run(["bash", os.path.join(HERE, "quickstart.sh")], env=env, capture_output=True,
                              text=True, timeout=30)
        self.assertEqual(done.returncode, 1)
        self.assertEqual(self.state["requests"], [])


if __name__ == "__main__":
    unittest.main()
