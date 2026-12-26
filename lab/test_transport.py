from datetime import datetime, timezone
import unittest

from . import agent, transport


class Transport(unittest.TestCase):
    def test_address(self):
        for ip in ("0.0.0.0", "224.1.2.3", "8.8.8.8", "169.254.1.1", "localhost"):
            with self.assertRaises(ValueError):
                transport.address(ip)
        for ip in ("127.0.0.1", "192.168.10.1", "172.20.2.3", "10.1.2.3"):
            self.assertEqual(transport.address(ip), ip)

    def test_windows(self):
        now = datetime(2026, 1, 1, 23, 30, tzinfo=timezone.utc)
        self.assertEqual(agent.window((22, 6), now), 23400)
        self.assertEqual(agent.window((0, 7), now), 0)
        self.assertEqual(agent.window((22, 24), now), 1800)
        self.assertGreaterEqual(agent.window((0, 24), now), 86400)
