import unittest

from bench.observer import check_stock
from . import cpu_modes, evidence, test_limits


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

    def test_missing_and_decreasing_counters(self):
        for suffix in (b"", b" 1 1 1 0", b" 20 163840 6"):
            raw = snapshots()
            raw[2] = raw[2].replace(b" 20 163840 6 2\n", suffix+b"\n", 1)
            with self.assertRaises(evidence.Invalid):
                cpu_modes.read_probe(b"".join(raw), "worker", fenced=True, reads=True)
            with self.assertRaises(ValueError):
                check_stock.recount(raw, "worker", [], modes=True, fenced=True, reads=True)
