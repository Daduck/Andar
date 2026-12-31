"""Cross-check cost boundaries and closed, bounded capture decoding."""
import gzip
from pathlib import Path
import tempfile
import unittest
import zlib

from bench.observer.check_cost import assess
from bench.observer.cost_groups import delta
from . import activity, observer, observer_events, range_cost


class CostTests(unittest.TestCase):
    def test_schedule(self):
        receipts = []
        for method, width in observer.CELLS:
            args = ("a"*32, method, width)
            keys = list(activity.tickets(*args, cost=True))
            self.assertEqual(keys[-1], f"{args[0]}:{method}-{width}-cold-5-1:end")
            raw = "".join(f"{key} clear 1 200 200 10\n" for key in keys).encode()
            self.assertEqual(activity.audit(raw, *args, cost=True)["members"], 24)
            for bad in (raw[:-1], raw.replace(b"clear", b"busy", 1), raw+raw):
                with self.assertRaises(ValueError):
                    activity.audit(bad, *args, cost=True)
            with self.assertRaises(ValueError):
                activity.audit(raw, *args)
            receipts.extend(keys)
        self.assertEqual(len(set(receipts)), 288)

    def test_cost(self):
        for drift, median, lower, expected in (
                (5, 5, 10, "within budget"), (6, 0, 0, "inconclusive"),
                (2, 6, 10, "diagnostic only"), (0, 4, 11, "diagnostic only")):
            base = [100, 4, 0]
            samples = [[base, [100+drift, 4, 0]]]
            for i, cost in enumerate((12, lower, median, -1, 0)):
                pair = [base, [100+cost, 4, 0]]
                samples.append(pair[::-1] if i % 2 else pair)
            result = assess(samples)
            self.assertEqual(result, observer_events.timing(samples))
            self.assertEqual(result["verdict"], expected)
            self.assertEqual(result["band"][:2], [-lower, -median])

    def test_diagnostics_keep_births_and_alternate_order(self):
        def member(mapped):
            groups = [dict(us=10, backend=dict(cpu_ns=40, voluntary=1),
                           workers=[dict(cpu_ns=11)], births=[]) for _ in range(4)]
            if mapped:
                groups[0]["births"].append(dict(cpu_ns=5))
                groups[0]["us"] += 8
                groups[2]["us"] -= 3
            return dict(mapped=mapped, groups=groups, us=sum(g["us"] for g in groups))

        a, b = member(False), member(True)
        row = delta([a, b], 1)
        self.assertEqual(row, delta([b, a], 2))
        self.assertEqual(row["all"]["cpu_ns"], 5)
        self.assertEqual(row["early"]["births"], 1)
        self.assertEqual(row["late"]["us"], -3)
        self.assertEqual(row["all"]["us"], 5)
        self.assertEqual(delta([a, a], 0)["all"]["us"], 0)
        with self.assertRaises(ValueError):
            delta([a, b], 2)
        b["groups"].pop()
        with self.assertRaises(ValueError):
            delta([a, b], 1)

    def test_closed_stream(self):
        data = gzip.compress(b"closed")
        self.assertEqual(range_cost.expand(data), b"closed")
        for bad in (data[:-1], data+data, data+b"x", b"not compressed",
                    gzip.compress(bytes((32 << 20)+1), compresslevel=1)):
            with self.assertRaises((ValueError, zlib.error)):
                range_cost.expand(bad)

    def test_reject_substitute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"stock.json").write_bytes(b'{"passed":true}')
            with self.assertRaisesRegex(ValueError, "prerequisite"):
                range_cost.qualify(root)
