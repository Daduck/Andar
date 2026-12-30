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
        for target in [dict(host=HOST, port=8791), dict(port=0), dict(host=HOST+"/app")]:
            with self.assertRaises(ValueError):
                check.reader(self.site, path, **target)
