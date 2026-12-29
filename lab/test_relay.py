import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from . import edition, relay


class RelayTests(unittest.TestCase):
    def review(self):
        return dict(budget=dict(checked=1, until=800, tabs=1, standard=True,
                               static_only=True, other=dict(storage=0, reads=0, writes=0)),
                    account="a"*32, host="lab.example.org", team="example.cloudflareaccess.com",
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

    @patch("lab.relay.access_check")
    @patch("lab.relay.subprocess.run")
    def test_only_send_to_reviewed_account_while_current(self, execute, access):
        approval = self.review()
        url = ("https://api.cloudflare.com/client/v4/accounts/" + approval["account"] +
               "/r2/buckets/andar-research-status/objects/status.json")
        sample = dict(version=1, checked=700, studies=list(relay.dashboard.STUDIES),
                      machines={k: dict(reachable=None, sample=None) for k in ("west", "south", "north")})
        plan = dict(method="PUT", url=url)
        with tempfile.TemporaryDirectory() as tmp, patch("lab.relay.time.time") as clock:
            review = Path(tmp)/"approval.json"
            status = Path(tmp)/"status.json"
            raw = edition.encode(sample)
            status.write_bytes(raw)
            review.write_bytes(edition.encode(approval))
            for result, end in [(dict(plan, method="POST"), 710), (dict(plan, url=url+"/extra"), 710),
                                (dict(plan, url=url.replace("a"*32, "b"*32)), 710), (plan, 800)]:
                execute.reset_mock()
                execute.return_value.stdout = edition.encode(result)
                clock.side_effect = [705, end]
                with self.assertRaises(ValueError):
                    relay.relay(status, "cf", review)
                self.assertEqual(execute.call_count, 1)
                self.assertEqual(execute.call_args.args[0][-1], "--dry-run")
            def revoke(*args, **kwargs):
                review.write_bytes(edition.encode(dict(approval, access=False)))
                return Mock(stdout=edition.encode(plan))

            execute.reset_mock()
            clock.side_effect = [705, 710]
            execute.side_effect = revoke
            with self.assertRaises(ValueError):
                relay.relay(status, "cf", review)
            self.assertEqual(execute.call_count, 1)
            review.write_bytes(edition.encode(approval))
            execute.reset_mock()
            clock.side_effect = [705, 710]
            execute.side_effect = [Mock(stdout=edition.encode(plan)),
                                   Mock(stdout=edition.encode(dict(key="status.json", size=len(raw))))]
            self.assertEqual(relay.relay(status, "cf", review), 700)
            preview, upload = execute.call_args_list
            self.assertEqual(preview.args[0], upload.args[0]+["--dry-run"])
            for call in (preview, upload):
                self.assertEqual(call.kwargs["env"]["CLOUDFLARE_ACCOUNT_ID"], approval["account"])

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
