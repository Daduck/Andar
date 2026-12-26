from datetime import datetime, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import agent, evidence as e, transport


class Transport(unittest.TestCase):
    def test_address(self):
        for ip in ("0.0.0.0", "224.1.2.3", "8.8.8.8", "169.254.1.1", "localhost"):
            with self.assertRaises(ValueError):
                transport.address(ip)
        for ip in ("127.0.0.1", "192.168.10.1", "172.20.2.3", "10.1.2.3"):
            self.assertEqual(transport.address(ip), ip)

    @patch("lab.agent.receipt.revision", return_value="pin")
    @patch("lab.agent.e.identity", return_value={})
    @patch("lab.agent.call", side_effect=[e.Invalid(), OSError(), {"status": "paused"}])
    def test_lost_enrollment_ack(self, call, identity, revision):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            invite = root / "worker.invite"
            transport.save(invite, dict(code="private", revision="pin"))
            caps = dict(memory_mib=256, lanes=2, seconds=300, cpu_seconds=600, trials=12, disk_mib=512)
            files = [e.ROOT / "experiments/local.json"]
            with self.assertRaises(OSError):
                agent.enroll(root, invite, files, caps)
            token = agent.read(root / "enrolling.json")["token"]
            agent.enroll(root, invite, files, caps)
            self.assertEqual(agent.read(root / "worker.json")["token"], token)
            self.assertEqual(call.call_count, 3)

    def test_windows(self):
        now = datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(agent.window((22, 6), now), 23400)
        self.assertEqual(agent.window((0, 7), now), 0)
        self.assertEqual(agent.window((22, 24), now), 1800)
        self.assertGreaterEqual(agent.window((0, 24), now), 86400)
