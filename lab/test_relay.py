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
        response.getheader.return_value = "https://example.cloudflareaccess.com/cdn-cgi/access/login/lab.example.org"
        relay.guard(self.review(), 2)
        self.assertEqual([c.args[1] for c in client.return_value.request.call_args_list],
                         ["/dashboard/", "/status.json"])
        response.getheader.return_value = "https://example.cloudflareaccess.com/cdn-cgi/access/login/other"
        with self.assertRaises(ValueError):
            relay.guard(self.review(), 2)
        response.getheader.return_value = "https://example.cloudflareaccess.com.invalid/cdn-cgi/access/login/lab.example.org"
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
        sample = dict(version=1, checked=700, studies=list(relay.dashboard.STUDIES),
                      machines={k: dict(reachable=None, sample=None) for k in ("west", "south", "north")})
        with tempfile.TemporaryDirectory() as tmp, patch("lab.relay.time.time") as clock:
            review = Path(tmp)/"approval.json"
            status = Path(tmp)/"status.json"
            raw = edition.encode(sample)
            status.write_bytes(raw)
            review.write_bytes(edition.encode(approval))
            for end in (800, 820):
                approval["budget"]["until"] = 800 if end == 800 else 900
                review.write_bytes(edition.encode(approval))
                clock.side_effect = [705, end]
                with self.assertRaises(ValueError):
                    relay.relay(status, "cf", review)

            def revoke(*args):
                review.write_bytes(edition.encode(dict(approval, access=False)))

            clock.side_effect = [705, 710]
            access.side_effect = revoke
            with self.assertRaises(ValueError):
                relay.relay(status, "cf", review)
            execute.assert_not_called()
            review.write_bytes(edition.encode(approval))
            access.side_effect = None
            clock.side_effect = [705, 710]
            with patch.object(relay, "upload") as send:
                self.assertEqual(relay.relay(status, "cf", review), 700)
                send.assert_called_once()
                self.assertEqual(send.call_args.args[0], approval["account"])
                self.assertEqual(send.call_args.args[2], raw)

    @patch("lab.relay.subprocess.run")
    def test_bucket_only_put_and_receipt(self, execute):
        account = "a"*32
        url = f"https://{account}.r2.cloudflarestorage.com/andar-research-status/status.json"
        def send():
            relay.upload(account, Path("status.json"), b"{}")

        with patch.dict(relay.os.environ, ANDAR_R2_KEY_ID="b"*32, ANDAR_R2_SECRET="bad\n"):
            with self.assertRaises(ValueError):
                send()
        execute.assert_not_called()
        with patch.dict(relay.os.environ, ANDAR_R2_KEY_ID="b"*32, ANDAR_R2_SECRET="c"*64):
            valid = f'200\n{url}\n2\n"' + "d"*32 + '"'
            for bad in ("", "200", valid.replace("200", "302"), valid.replace("\n2\n", "\n3\n"),
                        valid.replace(url, url+"/"), valid[:-1]):
                execute.return_value.stdout = bad.encode()
                with self.assertRaises(ValueError):
                    send()
            execute.return_value.stdout = valid.encode()
            send()
            call = execute.call_args
            args = call.args[0]
            self.assertEqual(args[-1], url)
            self.assertEqual(args[1], "--disable")
            self.assertIn("Cache-Control: private, no-store", args)
            self.assertIn("x-amz-content-sha256: "+edition.digest(b"{}"), args)
            self.assertNotIn("--location", args)
            self.assertNotIn("c"*64, repr((args, call.kwargs["env"])))
            self.assertIn(b"c"*64, call.kwargs["input"])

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
