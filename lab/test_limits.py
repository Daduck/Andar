import unittest

from bench.observer import check_limits, check_stock
from . import activity, cpu_modes, evidence, limits, scan_groups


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

    def test_worker_endpoints_and_strict_thresholds(self):
        raw = snapshots()
        groups, backend = check_stock.recount(raw, "worker", [], modes=True, fenced=True)
        member = dict(width=8, groups=groups, cpu=backend, profile=[4425]*32, exposed=True)
        self.assertEqual(limits.counters(member), check_limits.endpoints(raw, groups, backend))
        self.assertEqual(limits.counters(member)["worker_user_ticks"], 4)
        for drop, rise, expected in [(2, 7, False), (3, 6, False), (3, 7, True)]:
            changed = dict(backend, kernel_ticks=backend["kernel_ticks"]-drop)
            extra = dict(groups[0]["births"][0], kernel_ticks=rise)
            high = dict(member, width=128, cpu=changed,
                        groups=[dict(groups[0], births=[extra]), *groups[1:]])
            for pair in ([member, high], [high, member]):
                self.assertEqual(limits.compare(pair)["joint"], expected)
        with self.assertRaises(evidence.Invalid):
            limits.compare([member, dict(high, profile=[4424]*32)])

    def test_receipts_follow_the_actual_setting(self):
        nonce = "1"*32
        keys = list(activity.tickets(nonce, "worker", 128, alternate=True))
        self.assertEqual([k.split("-")[1] for k in keys[::3]], ["128", "8", "8", "128", "128", "8"]*2)
        raw = "".join(k+" clear 1 1 1 1\n" for k in keys).encode()
        self.assertEqual(activity.audit(raw, nonce, "worker", 128, alternate=True)["members"], 12)
        with self.assertRaises(evidence.Invalid):
            activity.audit(raw, nonce, "worker", 128)
