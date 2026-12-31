import json
import unittest

from bench.observer import check_stock
from . import evidence, exposure, test_exposure, waits


class Waits(unittest.TestCase):
    def test_native_io_and_invalid_fields(self):
        raw = test_exposure.fixture("cold", [4425]*32, False, 1_000_000)["cold.sql"]
        rows = [json.loads(line) for line in raw.splitlines()]
        for i, row in enumerate(rows[1:-1]):
            row[0]["Plan"]["Plans"][0].update({
                "I/O Count": 1475, "I/O Waits": i, "Average I/O Size": 3.0,
                "Average I/Os In Progress": 1.0, "Average Prefetch Distance": 2.45,
                "Max Prefetch Distance": 5, "Prefetch Capacity": 6})

        def encode():
            return "\n".join(map(json.dumps, rows)).encode()

        a, b = [], []
        exposure.plans(encode(), False, 1_000_000, io=a)
        check_stock.scans(encode(), timed=False, io=b)
        self.assertEqual(a, b)
        self.assertEqual([x["waits"] for x in a[1:]], list(range(1, 33)))
        self.assertEqual(a[1]["distance"], 2450)
        node = rows[-2][0]["Plan"]["Plans"][0]
        for key, value in (("I/O Count", 0), ("I/O Waits", 1476), ("I/O Waits", True),
                           ("Average I/O Size", 2.999), ("Average I/Os In Progress", 2),
                           ("Max Prefetch Distance", 1), ("Prefetch Capacity", 4)):
            previous, node[key] = node[key], value
            with self.assertRaises(evidence.Invalid):
                exposure.plans(encode(), False, 1_000_000, io=[])
            with self.assertRaises(ValueError):
                check_stock.scans(encode(), timed=False, io=[])
            node[key] = previous

    def test_joint_rule_including_exact_cutoffs(self):
        a = dict(scans=32, count=100, waits=20, distance=100000, switches=100, cpu=1000)
        b = dict(a, waits=60, distance=68000, switches=101, cpu=1050)
        self.assertTrue(waits.match(a, b))
        for change in (dict(waits=59), dict(distance=68001), dict(switches=100), dict(cpu=1049)):
            self.assertFalse(waits.match(a, {**b, **change}))
        with self.assertRaises(evidence.Invalid):
            waits.match(a, dict(b, count=99))
