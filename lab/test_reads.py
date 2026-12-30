import unittest

from bench.observer import check_limits, check_stock
from . import activity, cpu_modes, evidence, read_calls, test_limits


def snapshots():
    result = []
    for i, sample in enumerate(test_limits.snapshots()):
        lines = []
        for line in sample.splitlines():
            if line.startswith((b"worker ", b"backend ")):
                line += f" {i*10} {i*81920} {i*3} {i}".encode()
            lines.append(line+b"\n")
        result.append(b"".join(lines))
    return result


class Reads(unittest.TestCase):
    def test_worker_first_reading_and_replay(self):
        raw = snapshots()
        parsed = cpu_modes.read_probe(b"".join(raw), "worker", fenced=True, reads=True)
        actual = check_stock.recount(raw, "worker", [], modes=True, fenced=True, reads=True)
        self.assertEqual(actual, (parsed["groups"], parsed["total"]))
        self.assertEqual(actual[0][0]["births"][0]["calls"], 10)
        self.assertEqual(actual[0][2]["workers"][-1]["returned"], 81920)
        self.assertEqual(actual[0][3]["backend"]["voluntary"], 3)
        self.assertEqual(read_calls.totals(parsed), check_limits.endpoints(raw, *actual, reads=True))

    def test_orders_and_joint_threshold(self):
        sizes = [8, 16, 16, 24, 24, 128]
        for first, expected in ((8, sizes), (128, sizes[::-1])):
            keys = list(activity.tickets("1"*32, "worker", first, alternate=True, reads=True))
            self.assertEqual([int(k.split("-")[1]) for k in keys[::3]], expected*2)
        base = {role+"_"+key: 100 for role in ("backend", "worker")
                for key in ("calls", "voluntary", "cpu_ns")}
        reduced = dict.fromkeys(base, 95)
        self.assertTrue(read_calls.compare(base, reduced))
        for k in reduced:
            self.assertFalse(read_calls.compare(base, {**reduced, k: 96}))
        self.assertFalse(read_calls.compare(dict.fromkeys(base, 0), dict.fromkeys(base, 0)))

    def test_unchanged_control_requires_identical_mix(self):
        cells = []
        for size in (8, 16, 24, 128):
            hist = {8: [6], 16: [0, 3], 24: [0, 0, 2], 128: [0, 0, 2]+[0]*13}[size]
            row = dict(profile=[6]*32, histograms=[hist]*32)
            cells.append(dict(method="worker", width=size, buffers={"16": dict(cold=row, stream=row)}))
        read_calls.qualify(dict(cells=cells))
        row["histograms"][0] = [0, 1, 0, 1]+[0]*12
        with self.assertRaisesRegex(evidence.Invalid, "completion mix"):
            read_calls.qualify(dict(cells=cells))

    def test_missing_and_decreasing_counters(self):
        for suffix in (b"", b" 1 1 1 0", b" 20 163840 6"):
            raw = snapshots()
            raw[2] = raw[2].replace(b" 20 163840 6 2\n", suffix+b"\n", 1)
            with self.assertRaises(evidence.Invalid):
                cpu_modes.read_probe(b"".join(raw), "worker", fenced=True, reads=True)
            with self.assertRaises(ValueError):
                check_stock.recount(raw, "worker", [], modes=True, fenced=True, reads=True)
