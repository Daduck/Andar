import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import access_check as check, dashboard, edition


HOST = "lab.example.org"
TEAM = "example.cloudflareaccess.com"


class AccessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        files = {name: b"test" for name in ("_headers", "index.html", "history.json", "roadmap.json")}
        files.update({path[1:]: b"asset" for path in dashboard.ASSETS})
        for study in dashboard.STUDIES:
            files[study+"/index.html"] = b"study"
            files[study+"/progress.json"] = b"progress"
        files["history/7b/"+edition.digest(b"old")+".json"] = b"old"
        self.site = edition.install(files, Path(tmp.name))
        self.paths = {"/"+p.removesuffix("index.html") for p in files if p != "_headers"}
        self.paths.add("/status.json")

    @patch("lab.relay.http.client.HTTPSConnection")
    def test_challenge_every_route_once_and_stop_on_first_open_route(self, client):
        conn = client.return_value
        login = Mock(status=302)
        login.getheader.return_value = f"https://{TEAM}/cdn-cgi/access/login/{HOST}"
        conn.getresponse.return_value = login
        self.assertEqual(check.anonymous(self.site, HOST, TEAM), len(self.paths))
        paths = [call.args[1] for call in conn.request.call_args_list]
        self.assertEqual(paths[:2], ["/", "/status.json"])
        self.assertEqual(set(paths), self.paths)
        self.assertEqual(len(paths), len(self.paths))
        conn.reset_mock()
        conn.getresponse.side_effect = [login, login, Mock(status=200, getheader=lambda *_: "")]
        with self.assertRaisesRegex(ValueError, "challenge missing"):
            check.anonymous(self.site, HOST, TEAM)
        self.assertEqual(conn.close.call_count, 3)

    @patch("lab.relay.http.client.HTTPSConnection")
    def test_only_the_reviewed_landing_page_can_be_public(self, client):
        private = {f.relative_to(self.site).as_posix():f.read_bytes()
                   for f in self.site.rglob("*") if f.is_file()}
        split = edition.split_site(private)
        site = edition.install(split, self.site.parent)
        self.assertIn(b"Cache-Control: no-cache, no-transform\n", split["_headers"])
        self.assertIn(b"Cache-Control: private, no-store, no-transform\n", split["_headers"])
        legacy = dict(split, _headers=split["_headers"].replace(b", no-transform", b""))
        check.preview.routes(edition.install(legacy, self.site.parent))
        with self.assertRaises(ValueError):
            check.preview.routes(edition.install(dict(split, _headers=b""), self.site.parent))
        routes = check.preview.routes(site)
        self.assertTrue(all(path == "/" or path.startswith("/dashboard/") for path in routes))
        extra_pages = {"dashboard"+p+"index.html":routes["/dashboard/"] for p in dashboard.SECTIONS}
        complete = {**split, **extra_pages}
        check.preview.routes(edition.install(complete, self.site.parent))
        for step in ("7c.2b", "7d.1", "7d.2", "7d.3", *dashboard.SCHEDULED, *dashboard.PROCESS, *dashboard.ENDURANCE):
            missing = dict(complete)
            del missing[f"dashboard/experiments/{step}/index.html"]
            with self.assertRaises(ValueError):
                check.preview.routes(edition.install(missing, self.site.parent))
        complete["dashboard/roadmap/index.html"] = b"other"
        with self.assertRaises(ValueError):
            check.preview.routes(edition.install(complete, self.site.parent))
        del complete["dashboard/roadmap/index.html"]
        with self.assertRaises(ValueError):
            check.preview.routes(edition.install(complete, self.site.parent))
        page = routes["/"]
        self.assertNotIn(b"<script", page)
        self.assertNotIn(b"status.json", page)
        self.assertIn(b'href="/dashboard/"', page)
        with patch.object(check.relay, "access_check") as challenge:
            check.anonymous(site, HOST, TEAM)
            self.assertEqual({c.args[2] for c in challenge.call_args_list},
                             (routes.keys()-{"/"}) | {"/status.json", "/dashboard"})
        response = client.return_value.getresponse.return_value
        response.status = 200
        response.read.return_value = page
        response.getheader.return_value = dashboard.public_policy(page)
        check.public_page(site, HOST)
        response.read.return_value = routes["/dashboard/"]
        with self.assertRaises(ValueError):
            check.public_page(site, HOST)
        for extra in ({"history.json":b"old"}, {"index.html":b"private"}):
            with self.assertRaises(ValueError):
                check.preview.routes(edition.install({**split, **extra}, self.site.parent))

    def test_loopback_history_requires_matching_projections(self):
        files = {path[1:]+"index.html" if path.endswith("/") else path[1:]:data
                 for path, data in check.preview.routes(self.site).items()}
        files["_headers"] = b"headers"
        studies = {"/"+name:b"{}" for name in files if name.endswith("/progress.json")}
        studies["/5a/progress.json"] = b'{"pressure":{"hosts":[{"revision":"local"}]}}'
        studies["/5b/progress.json"] = b'{"digest":"local"}'
        files.update({name[1:]:b"{}" for name in studies})
        files["5a/progress.json"] = b'{"pressure":{"hosts":[{"revision":"reviewed"}]}}'
        for package in (files, edition.split_site(files)):
            site = edition.install(package, self.site.parent)
            history = dashboard.archive_routes(site, studies)
            self.assertEqual(set(history), {"/history.json", "/history/7b/"+edition.digest(b"old")+".json"})
            with self.assertRaises(ValueError):
                dashboard.archive_routes(site, {**studies, "/7b/progress.json":b"[]"})
            with self.assertRaises(ValueError):
                dashboard.archive_routes(site, {})
            with self.assertRaises(ValueError):
                dashboard.listener(studies, 0, dashboard.private_lan("192.168.1.1/24"), archive=site)

    @patch("lab.relay.http.client.HTTPSConnection")
    def test_validate_before_network(self, client):
        for host, team in [(HOST+":443", TEAM), (HOST, "user@"+TEAM), ("https://"+HOST, TEAM)]:
            with self.assertRaises(ValueError):
                check.anonymous(self.site, host, team)
        (self.site/"history.json").write_bytes(b"edited")
        with self.assertRaises(ValueError):
            check.anonymous(self.site, HOST, TEAM)
        client.assert_not_called()

    def test_private_check_pins_origin_and_exact_bytes_without_copying_sample(self):
        path = self.site.parent/"status.json"
        sample = check.preview.signal(path)
        path.write_text(json.dumps(sample))
        for target, origin, data in [
            (dict(host=HOST), "https://"+HOST, edition.encode(sample)),
            (dict(port=8791), "http://127.0.0.1:8791", path.read_bytes()),
        ]:
            code = check.reader(self.site, path, **target)
            self.assertIn(origin, code)
            self.assertIn(edition.digest(data), code)
            self.assertIn(edition.digest(b"old"), code)
            self.assertNotIn('"machines"', code)
            self.assertNotIn("/* review */", code)
            self.assertNotIn("/* collect */", code)
        for target in [dict(host=HOST, port=8791), dict(port=0), dict(host=HOST+"/app")]:
            with self.assertRaises(ValueError):
                check.reader(self.site, path, **target)

    def test_receipt_binds_the_paths_and_content_including_the_exact_sample(self):
        private = {f.relative_to(self.site).as_posix():f.read_bytes()
                   for f in self.site.rglob("*") if f.is_file()}
        split = edition.split_site(private)
        site = edition.install(split, self.site.parent)
        path = self.site.parent/"status.json"
        sample = check.preview.signal(path)
        path.write_text(json.dumps(sample))
        hashes = {p:edition.digest(data) for p, data in check.preview.routes(site).items()}
        for route in hashes:
            self.assertIn(edition.encode(route), split["dashboard/dashboard.js"])
        archive = f"{len(hashes)} static files · status excluded · SHA-256 " + edition.digest(edition.encode(hashes))
        self.assertEqual(check.archive_receipt(site), archive)
        with self.assertRaises(ValueError):
            check.archive_receipt(self.site)
        hashes["/status.json"] = edition.digest(edition.encode(sample))
        expected = f"{len(hashes)} files · sample 1 · SHA-256 " + edition.digest(edition.encode(hashes))
        self.assertEqual(check.receipt(site, path), expected)
        self.assertNotEqual(check.receipt(site, path, local=True), expected)
        path.write_bytes(edition.encode(dict(sample, checked=2)))
        self.assertNotEqual(check.receipt(site, path), expected)
