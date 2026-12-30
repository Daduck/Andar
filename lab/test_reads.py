import unittest

from bench.observer import check_limits, check_stock
from . import activity, cpu_modes, evidence, read_calls, read_windows, test_limits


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
    def test_control_uses_strict_unrounded_median(self):
        baseline = {role+"_"+key: 10000000 for role in ("backend", "worker")
                    for key in ("calls", "voluntary", "cpu_ns")}
        pairs = {p+"-24-128": [dict(first=n, low=baseline, high=baseline.copy())
                               for n in (24, 128, 24, 128)] for p in ("stream", "cold")}
        group = pairs["cold-24-128"]
        for sign in (-1, 1):
            for pair in group:
                pair["high"]["worker_calls"] = 10000000+sign*1999999
            self.assertTrue(read_windows.control(pairs)["passed"])
            for pair in group[1:]:
                pair["high"]["worker_calls"] += sign
            self.assertFalse(read_windows.control(pairs)["passed"])
        group[1]["first"] = 24
        with self.assertRaisesRegex(evidence.Invalid, "control order"):
            read_windows.control(pairs)

    def test_serial_gate_checks_each_scan(self):
        sample = dict(starts=2, peak=1, overlapping=0, sequence="a")
        traces = {f"worker-{n}-16-{p}": [sample.copy() for _ in range(32)]
                  for n in (24, 128) for p in ("stream", "cold")}
        read_calls.serial_gate(traces)
        cold = traces["worker-128-16-cold"]
        for change in (dict(starts=1), dict(sequence="b"), dict(peak=2), dict(overlapping=1)):
            cold[-1] = {**sample, **change}
            with self.assertRaises(evidence.Invalid):
                read_calls.serial_gate(traces)
        cold.pop()
        with self.assertRaises(evidence.Invalid):
            read_calls.serial_gate(traces)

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

    def reference(self):
        cells = []
        for size in (8, 16, 24, 128):
            hist = {8: [6], 16: [0, 3], 24: [0, 0, 2], 128: [0, 0, 2]+[0]*13}[size]
            row = dict(profile=[6]*32, histograms=[hist]*32)
            cells.append(dict(method="worker", width=size, buffers={"16": dict(cold=row, stream=row)}))
        return dict(cells=cells)

    def test_unchanged_control_requires_identical_mix(self):
        reference = self.reference()
        read_calls.qualify(reference)
        row = reference["cells"][-1]["buffers"]["16"]["cold"]
        row["histograms"][0] = [0, 1, 0, 1]+[0]*12
        with self.assertRaisesRegex(evidence.Invalid, "completion mix"):
            read_calls.qualify(reference)

    def test_window_reversal_and_new_worker(self):
        reference = self.reference()

        def member(width):
            groups = []
            for start in (1, 9, 17, 25):
                counters = dict.fromkeys(("calls", "voluntary", "cpu_ns", "returned",
                                          "kernel_ticks", "user_ticks", "involuntary"), 10)
                if width == 8 and start == 1:
                    counters["cpu_ns"] = 20
                groups.append(dict(first=start, backend=counters, throttles=0,
                                   workers=[counters] if start > 9 else [],
                                   births=[counters] if start == 9 else []))
            return dict(width=width, exposed=True, profile=[6]*32, groups=groups)

        cells = []
        for width in (8, 128, 8, 128):
            order = (8, 16, 24, 128) if width == 8 else (128, 24, 16, 8)
            pairs = [[member(x), member(y)] for x, y in zip(order, order[1:])]
            cells.append(dict(method="worker", width=width, stream=pairs, cold=pairs))
        stock = dict(cells=cells, summary=read_calls.summarize(cells, reference))
        result = read_windows.windows(stock, reference)
        self.assertEqual(result["1-8"]["8-16"]["median_pct"]["cpu_ns"], -50)
        self.assertIsNone(result["1-8"]["8-16"]["worker_pct"]["cpu_ns"])
        self.assertEqual(result["9-32"]["8-16"]["median_pct"]["cpu_ns"], 0)
        self.assertEqual(result["9-32"]["fewer"]["births"], 32)
        self.assertEqual(result["1-32"]["unchanged"]["involuntary"], [560, 560])
        pairs[0][0]["groups"][1]["first"] = 8
        with self.assertRaisesRegex(evidence.Invalid, "scan windows"):
            read_windows.windows(stock, reference)

    def test_missing_and_decreasing_counters(self):
        for suffix in (b"", b" 1 1 1 0", b" 20 163840 6"):
            raw = snapshots()
            raw[2] = raw[2].replace(b" 20 163840 6 2\n", suffix+b"\n", 1)
            with self.assertRaises(evidence.Invalid):
                cpu_modes.read_probe(b"".join(raw), "worker", fenced=True, reads=True)
            with self.assertRaises(ValueError):
                check_stock.recount(raw, "worker", [], modes=True, fenced=True, reads=True)
