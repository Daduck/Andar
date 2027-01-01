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

    def test_private_history(self):
        from . import operations as ops
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with self.assertRaises(ValueError):
                d.listener({}, 0, d.private_lan("192.168.1.1/24"), operations=root)
            with self.assertRaises(ValueError):
                d.listener({"/history.json": b"[]"}, 0, operations=root)
            observed = ops.manager(dict(state="finished", started="2027-01-02T00:00:00Z",
                                       ended="2027-01-02T00:01:00Z", exit_code=0, job="private"))
            ops.record(root, "south", "7d", observed)
            ops.record(root, "west", "7c.2", (10, 25, "running", 2, 24), wait=5)
            ops.record(root, "west", "7c.2", (10, 30, "interrupted", 3, 24), wait=5)
            with self.assertRaises(ValueError):
                ops.record(root, "west", "7c.2", (10, 31, "finished", 24, 24))
            latest, refusal = ops.history(root)
            self.assertNotIn("job", latest)
            self.assertEqual(refusal["done"], 3)
            for bad in (dict(path="private"), dict(disk=True), dict(wait=-1), dict(state="finished")):
                with self.assertRaises(ValueError):
                    ops.validate(refusal | bad)

    def test_loopback_tasks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"tasks"
            task = dict(study="7c.1", state="running", at=100, since=10,
                        done=72, total=288, wait=30, interruptions=1)
            with self.assertRaises(ValueError):
                d.listener({}, 0, d.private_lan("192.168.1.1/24"), tasks=path)
            with self.assertRaises(ValueError):
                d.listener({"/dashboard/": b""}, 0, signal=path)
            with d.listener({}, 0, tasks=path, signal=Path(tmp)/"missing") as srv:
                worker = threading.Thread(target=srv.serve_forever)
                worker.start()
                try:
                    def get(route):
                        conn = HTTPConnection("127.0.0.1", srv.server_port, timeout=5)
                        conn.request("GET", route)
                        response = conn.getresponse()
                        data = response.read()
                        conn.close()
                        return response.status, data
                    path.write_text(json.dumps(dict(west=task)))
                    self.assertIn(b"data-tasks", get("/")[1])
                    self.assertEqual(json.loads(get("/tasks.json")[1]), dict(west=task))
                    self.assertEqual(get("/status.json")[0], 503)
                    for bad in [dict(done=True), dict(since=99), dict(state="finished"),
                                dict(path="secret"), dict(study="secret"), dict(wait=-1)]:
                        path.write_text(json.dumps(dict(west=task | bad)))
                        code, raw = get("/tasks.json")
                        self.assertEqual(code, 503)
                        self.assertNotIn(b"secret", raw)
                finally:
                    srv.shutdown()
                    worker.join()

    def test_only_private_subnet(self):
        for address in ("0.0.0.0/24", "192.168.1.0/24", "10.1.1.255/24",
                        "10.1.1.1/8", "127.0.0.1/24", "100.64.0.1/24", "8.8.8.8/24", "::1"):
            with self.assertRaises(ValueError):
                d.private_lan(address)

    def test_local_forwarding_progress(self):
        import os
        from . import activity
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "sync-8"
            nonce = "0"*32
            keys = list(activity.tickets(nonce, "sync", 8, cost=True))

            def row():
                return d.forwarding(root, True)["units"][name]

            def journal(attempt, stop=False):
                path = root/name/str(attempt)
                trial = path/"runs"/"trial"
                trial.mkdir(parents=True)
                unit = dict(name=name, attempt=attempt, study="local-rehearsal")
                (trial/"request.json").write_text(json.dumps(dict(nonce=nonce, unit=unit)))
                log = path/"host.log"
                log.write_text(keys[0]+" busy 1 0 0 0\n" if stop else "")
                return log

            self.assertEqual(row(), {"state":"missing"})
            first = journal(1, True)
            self.assertEqual(row()["state"], "busy")
            second = journal(2)
            self.assertEqual(row()["prior"], "busy")
            self.assertEqual(row()["state"], "empty")
            data = [key+" clear 1 0 0 0\n" for key in keys]
            second.write_text("".join(data[:7]))
            self.assertEqual(row(), dict(state="incomplete", done=2, attempt=2, prior="busy"))
            os.utime(second, (1, 1))
            self.assertEqual(row()["state"], "stale")
            second.write_text("".join(data))
            self.assertEqual(row()["state"], "recorded")
            self.assertEqual(row()["done"], 24)
            self.assertEqual(d.forwarding(root, False)["units"][name], dict(state="invalid"))
            first.write_text(data[0])
            self.assertEqual(row()["state"], "invalid")
            first.write_text("private"*3000)
            self.assertEqual(row()["state"], "invalid")
            with d.listener({}, 0, matrix=(root, True)) as srv:
                worker = threading.Thread(target=srv.serve_forever)
                worker.start()
                try:
                    for url, token in [("/", b"data-matrix"), ("/forwarding.json", b"invalid")]:
                        client = HTTPConnection(*srv.server_address, timeout=3)
                        client.request("GET", url)
                        data = client.getresponse().read()
                        client.close()
                        self.assertIn(token, data)
                        self.assertNotIn(b"privateprivate", data)
                        self.assertNotIn(nonce.encode(), data)
                finally:
                    srv.shutdown()
                    worker.join()
            with self.assertRaises(ValueError):
                d.listener({}, 0, d.private_lan("192.168.1.1/24"), matrix=(root, True))
            with self.assertRaises(ValueError):
                d.listener({"/dashboard/":b""}, 0, matrix=(root, True))

    def test_physical_log_requires_matching_request(self):
        from . import activity
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root/"worker-128"/"1"
            trial = path/"runs"/"trial"
            trial.mkdir(parents=True)
            nonce = "a"*32
            unit = dict(name="worker-128", attempt=1, study="forward-units-v1",
                        guest="b"*64, boot="c"*64)
            request = trial/"request.json"
            request.write_text(json.dumps(dict(nonce=nonce, unit=unit)))
            key = next(activity.tickets(nonce, "worker", 128, cost=True))
            (path/"host.log").write_text(key+" clear 1 501 501 5\n")
            result = d.forwarding(root, False)
            self.assertEqual(result["units"]["worker-128"]["state"], "gap")
            for value in (nonce, unit["guest"], unit["boot"]):
                self.assertNotIn(value, json.dumps(result))
            self.assertEqual(d.forwarding(root, True)["units"]["worker-128"]["state"], "invalid")
            request.write_text(json.dumps(dict(nonce="d"*32, unit=unit)))
            self.assertEqual(d.forwarding(root, False)["units"]["worker-128"]["state"], "invalid")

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
                for path in ("/", "/5a/", "/5a/progress.json", "/dashboard.js", "/status.json", *d.SECTIONS):
                    self.assertEqual(request(path), 200)
                for path in ("/experiments/7d/raw/", "/roadmap/?debug", "/pins.json", "/forwarding.json", "/5b/", "/../runs/", "/5a/progress.json?file=secret"):
                    self.assertEqual(request(path), 404)
                self.assertEqual(request("/", {"Host": "other"}), 403)
                self.assertEqual(request("/", method="POST"), 501)
                srv.lan = d.private_lan("192.168.1.1/24")
                self.assertEqual(request("/"), 403)
            finally:
                srv.shutdown()
                worker.join()
