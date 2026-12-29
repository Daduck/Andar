import hashlib
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest

from . import dashboard as d


class DashboardTests(unittest.TestCase):
    def test_exact_pins_and_top_level_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root/"5a.json"

            def pin():
                digest = hashlib.sha256(data.read_bytes()).hexdigest()
                (root/"pins.json").write_text(json.dumps({"5a": digest}))

            data.write_bytes(b'{"version":1,"pressure":{"hosts":[]}}')
            pin()
            self.assertEqual(list(d.read_studies(root)), ["/5a/progress.json"])
            data.write_bytes(b'{"version":1,"pressure":{"hosts":[]},"path":"private"}')
            with self.assertRaises(ValueError):
                d.read_studies(root)
            pin()
            with self.assertRaises(ValueError):
                d.read_studies(root)

    def test_status_age_and_types(self):
        for sample in [(time.time()-185, True, False), (time.time(), "secret", 1)]:
            out = json.loads(d.status({}, sample))
            self.assertEqual(out["peers"], [None, None])
        out = json.loads(d.status({}, (time.time(), True, False)))
        self.assertEqual(out["peers"], [True, False])

    def test_only_private_subnet(self):
        for address in ("0.0.0.0/24", "192.168.1.0/24", "10.1.1.255/24",
                        "10.1.1.1/8", "127.0.0.1/24", "100.64.0.1/24", "8.8.8.8/24", "::1"):
            with self.assertRaises(ValueError):
                d.private_lan(address)

    def test_routes(self):
        with d.listener({"/5a/progress.json": b"{}"}, 0) as srv:
            with self.assertRaises(OSError):
                d.listener({}, srv.server_port)
            worker = threading.Thread(target=srv.serve_forever)
            worker.start()

            def request(path, headers=None, method="GET"):
                client = HTTPConnection(*srv.server_address, timeout=3)
                try:
                    client.request(method, path, headers=headers or {})
                    response = client.getresponse()
                    response.read()
                    return response.status
                finally:
                    client.close()

            try:
                for path in ("/", "/5a/", "/5a/progress.json", "/dashboard.js", "/status.json"):
                    self.assertEqual(request(path), 200)
                for path in ("/pins.json", "/5b/", "/../runs/", "/5a/progress.json?file=secret"):
                    self.assertEqual(request(path), 404)
                self.assertEqual(request("/", {"Host": "other"}), 403)
                self.assertEqual(request("/", method="POST"), 501)
                srv.lan = d.private_lan("192.168.1.1/24")
                self.assertEqual(request("/"), 403)
            finally:
                srv.shutdown()
                worker.join()
