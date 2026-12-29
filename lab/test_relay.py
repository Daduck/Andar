import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from . import edition, relay


class RelayTests(unittest.TestCase):
    def review(self):
        return dict(budget=dict(checked=1, until=800, tabs=1, standard=True,
                               static_only=True, other=dict(storage=0, reads=0, writes=0)),
                    host="lab.example.org", team="example.cloudflareaccess.com",
                    access=True, no_cache=True, private_routes=True)

    @patch("lab.relay.http.client.HTTPSConnection")
    def test_require_protected_origin_and_status(self, client):
        response = client.return_value.getresponse.return_value
        response.status = 302
        response.getheader.return_value = "https://example.cloudflareaccess.com/cdn-cgi/access/login/lab"
        relay.guard(self.review(), 2)
        self.assertEqual(client.return_value.request.call_count, 2)
        response.getheader.return_value = "https://example.cloudflareaccess.com.invalid/cdn-cgi/access/login/lab"
        with self.assertRaises(ValueError):
            relay.guard(self.review(), 2)
        response.status = 200
        with self.assertRaises(ValueError):
            relay.guard(self.review(), 2)
        with self.assertRaises(ValueError):
            relay.guard(self.review(), 800)

    @patch("lab.relay.subprocess.run")
    def test_fail_closed(self, execute):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp)/"status.json"
            file.write_bytes(edition.encode(dict(version=1, checked=1, machines={}, studies=[])))
            with self.assertRaises(ValueError):
                relay.relay(file, "cf")
        execute.assert_not_called()

    @patch("lab.relay.time.sleep", side_effect=[None, None, KeyboardInterrupt])
    @patch("lab.relay.time.monotonic", return_value=0)
    @patch("lab.relay.dashboard.read_status", return_value={"checked": 100})
    @patch("lab.relay.relay", side_effect=[TimeoutError, 100])
    def test_backoff_recovery_and_deduplication(self, send, read, clock, sleep):
        with patch("builtins.print"), self.assertRaises(KeyboardInterrupt):
            relay.run("status", "cf", None, False)
        self.assertEqual(send.call_count, 2)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [120, 60, 60])
