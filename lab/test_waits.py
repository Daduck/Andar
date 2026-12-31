import json
import sys
import unittest

from bench.observer import check_demand, check_stock
from . import activity, demand, evidence, exposure, test_exposure, waits, wait_trace


class Waits(unittest.TestCase):
    def test_signal_is_not_a_sleep_and_lost_requests_fail(self):
        node = {"Andar mode": ord("n"), "Prefetch Capacity": 6, "I/O Waits": 2,
                "Andar IO": "0:1:0:0 1:2:0:5 3:3:2:45 "}
        row = wait_trace.trace(node, "n", 3, 6, 24)
        self.assertEqual(row["ahead"], 1)
        self.assertEqual(row["flags"], [0, 5, 45])
        for raw in ("0:1:0:0", "0:1:0:0 1:2:0:5 3:3:2:33", "0:1:0:0 1:2:0:5 3:3:2:109"):
            with self.assertRaises(evidence.Invalid):
                wait_trace.trace({**node, "Andar IO": raw}, "n", 3, 6, 24)
        with self.assertRaises(evidence.Invalid):
            wait_trace.trace(node, "h", 3, 6, 24)

    def test_intervention_order_and_specificity(self):
        order = [(24, "n"), (128, "n"), (24, "n"), (24, "h"), (128, "n"), (128, "h")]
        for first, expected in ((24, order), (128, order[::-1])):
            self.assertEqual([activity.intervention(first, i, j) for i in range(3) for j in range(2)],
                             expected)
            tickets = list(activity.tickets("1"*32, "worker", first, intervention_run=True))
            self.assertEqual([int(t.split("-")[1]) for t in tickets[::3]], [t[0] for t in expected]*2)
        baseline = dict(ahead=90, waits=30, signal=20, cpu=1000, count=100)
        held = dict(baseline, ahead=50, waits=70, signal=60, cpu=1050)
        bins = {}
        for profile in ("stream", "cold"):
            for step in ("normal", "24", "128"):
                bins[profile+"-"+step] = [
                    dict(normal=baseline, other=(held if step == "24" else baseline).copy(), reversed=r)
                    for r in (False, True)*2]
        for expected in (True, False):
            result = demand.evaluate(bins)["cold"]
            self.assertEqual(result["passed"], expected)
            self.assertEqual(check_demand.verdict(bins, "cold"), result)
            for pair in bins["cold-128"]:
                pair["other"]["cpu"] = 1100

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

    @unittest.skipIf(sys.platform == "win32", "requires native bash")
    def test_probe_server_arguments(self):
        import subprocess
        from . import switch_probe as s
        for pins, connections, expected in ((False, False, 20), (True, False, 24), (False, True, 48)):
            script = s.script(pins, connections).removeprefix(s.wait_trace.INIT)
            # Exercise the actual shell expansion without running a server.
            body = script.split("    pg_ctl ", 1)[0] + '    echo "$mb $setting $width $ANDAR_WAIT"\ndone'
            lines = subprocess.check_output(["bash", "-eu", "-c", body], text=True).splitlines()
            self.assertEqual(len(lines), expected)
            self.assertEqual(lines, lines[::-1])
            if connections:
                self.assertEqual(lines[:2], ["16 -c max_connections=80 16 p",
                                             "16 -c max_connections=80 16 n"])
                self.assertEqual(lines[23], "16 -c max_connections=120 128 n")
            else:
                self.assertEqual(lines[0], "16  24 p")

    def test_switch_probe_separates_signals_from_switches(self):
        from . import switch_probe
        node = {"Node Type": "Seq Scan", "Relation Name": "fixture",
                "Actual Rows": 1000000, "Actual Loops": 1,
                "Shared Read Blocks": 6, "Shared Hit Blocks": 4419,
                "I/O Count": 3, "I/O Waits": 2, "Average I/O Size": 2.0,
                "Average I/Os In Progress": 1.0, "Average Prefetch Distance": 1,
                "Max Prefetch Distance": 2, "Prefetch Capacity": 6,
                "Andar mode": ord("v"), "Andar IO": "0:1:0:109 1:2:0:45 3:3:2:0"}
        doc = [{"Plan": {"Node Type": "Aggregate", "Actual Rows": 1, "Plans": [node]}}]
        groups = switch_probe.scan(doc, "v", 24, True)["groups"]
        self.assertEqual(groups["direct"], dict(count=2, switches=1, signals=2,
                                                waits=2, signaled_switches=1))
        self.assertEqual(groups["ahead"]["switches"], 0)
        node.update({"Andar mode": ord("n"), "Andar IO": "0:1:0:61 1:2:0:45 3:3:2:0"})
        sample = switch_probe.scan(doc, "n", 24, True, pins=True)
        self.assertEqual((sample["ahead"], sample["largest"]), (1, 3))
        node["Andar IO"] = "0:1:0:61 2:2:0:45 3:3:2:0"
        with self.assertRaises(evidence.Invalid):
            switch_probe.scan(doc, "n", 24, True, pins=True)
        node["Andar mode"] = ord("v")
        for mode, warm in (("p", True), ("n", True), ("v", False)):
            with self.assertRaises(evidence.Invalid):
                switch_probe.scan(doc, mode, 24, warm)

    def test_joint_rule_including_exact_cutoffs(self):
        a = dict(scans=32, count=100, waits=20, distance=100000, switches=100, cpu=1000)
        b = dict(a, waits=60, distance=68000, switches=101, cpu=1050)
        self.assertTrue(waits.match(a, b))
        for change in (dict(waits=59), dict(distance=68001), dict(switches=100), dict(cpu=1049)):
            self.assertFalse(waits.match(a, {**b, **change}))
        with self.assertRaises(evidence.Invalid):
            waits.match(a, dict(b, count=99))
