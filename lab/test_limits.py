import unittest

from bench.observer import check_stock
from . import cpu_modes, evidence, scan_groups


def snapshots(start=102):
    shots = []
    for i in range(5):
        tick = 100+100*i
        rows = [f"backend 9 2 80 {400000000*i} {i} {i+1} {30*i} {10*i}",
                "worker 10 2 70 0 0 1 0 0", "worker 11 2 72 0 0 1 0 0"]
        if i:
            rows.append(f"worker 12 2 {start} {10000000*i} 0 {i} {i} 0")
        verify = ["verify "+" ".join(r.split()[:4]) for r in reversed(rows)]
        lines = [f"group {tick} {1000000*i} 0 0", *rows, "complete", *verify,
                 f"boundary {8*i} 100 {tick+1} {tick+2}"]
        shots.append(("\n".join(lines)+"\n").encode())
    return shots


class Boundaries(unittest.TestCase):
    def reject(self, shots):
        with self.assertRaises(evidence.Invalid):
            scan_groups.series(shots, "worker", [None]*32, modes=True, fenced=True)
        with self.assertRaises(ValueError):
            check_stock.recount(shots, "worker", [], modes=True, fenced=True)

    def test_strict_close(self):
        for start in (100, 101):
            self.reject(snapshots(start))
        raw = snapshots(102)
        parsed = cpu_modes.read_probe(b"".join(raw), "worker", fenced=True)
        first = parsed["groups"][0]["births"][0]
        self.assertEqual((first["start_cs"], first["user_ticks"]), (2, 1))
        self.assertEqual((parsed["groups"], parsed["total"]),
                         check_stock.recount(raw, "worker", [], modes=True, fenced=True))

    def test_census_and_release(self):
        for index, old, new in [
            (0, b"101 102", b"101 101"), (0, b"101 102", b"101 200"),
            (4, b"501 502", b"501 500"),
            (0, b"complete\n", b"complete\nverify worker 12 2 101\n"),
            (1, b"verify worker 12 2 102\n", b""),
            (2, b"worker 12 2 102", b"worker 13 2 102"),
            (2, b"worker 12 2 102", b"worker 12 2 103"),
        ]:
            with self.subTest(old=old, new=new):
                shots = snapshots()
                shots[index] = shots[index].replace(old, new)
                self.reject(shots)
