"""Cross-check cost boundaries and closed, bounded capture decoding."""
import gzip
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
import zlib

from bench.observer.check_cost import assess, member
from bench.observer.cost_groups import delta
from . import activity, exposure, observer, observer_events, range_cost
from .test_exposure import fixture


def scan_files(name, target, *, mapped):
    data = fixture(name, target, True, 1_000_000)
    data[name+".settings"] = data[name+".settings"].replace(b"8kB", b"128kB")
    for i in range(5):
        data[f"{name}.at{8*i}"] = (
            f"group {100+100*i} {1000000*i} 0 0\n"
            f"backend 9 2 80 {400000000*i} {i} {i+1} {30*i} {10*i} {i} {i} {i} {i}\n"
            f"complete\nverify backend 9 2 80 2\nboundary {8*i} 100 {101+100*i} {103+100*i}\n"
        ).encode()
    if mapped:
        slots = []
        for step in data.pop(name+".events").splitlines():
            slots.append((b"M2\0\0"+step[5:]).ljust(60, b"\0")+(len(slots)+1).to_bytes(4, "little"))
            planning = step == b"STEP prepare"
            pages = 1 if planning else 4425
            for start in range(0, pages, 16):
                length = min(16, pages-start)
                generation = len(slots)
                for phase in (b"B", b"E"):
                    result = (1, length, length*8192) if phase == b"E" else (0, 0, 0)
                    slots.append(observer_events.RECORD.pack(
                        b"A2", phase, b"A", 7, 42, generation, 9, 1663, 5, 13 if planning else 12, 0,
                        start, length, *result, len(slots)+1))
        data[name+".count"] = len(slots).to_bytes(4, "little")
        data[name+".events.gz"] = gzip.compress(b"".join(slots), compresslevel=1)
    return data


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

    def test_paired_scan_replay(self):
        target = [4425]*32
        name = "cold-2-0"
        data = scan_files(name, target, mapped=False)
        # The independent reader must recover the same warmup exclusion, width
        # distribution and scheduling groups as the primary parser.
        class Archive:
            def extractfile(self, key):
                return BytesIO(data[key])

        def parse(mapped):
            raw = data.copy()
            if mapped:
                raw[name+".events"], _ = observer_events.decode_mapped(
                    range_cost.expand(raw.pop(name+".events.gz")), raw.pop(name+".count"))
            row = exposure.member(raw, name, "sync", 128, {(1663, 5, 12, 0): (0, 4425),
                                  (1663, 5, 13, 0): (4425, 1)}, [], mapped,
                                  rows=1_000_000, stage="mapped-cost")
            self.assertFalse(raw)
            row["mapped"] = mapped
            return row

        def verify(row):
            return member(Archive(), name, "sync", 128, row["mapped"], target, row)

        self.assertEqual(verify(parse(False)), [4000, 141600, 0])
        data = scan_files(name, target, mapped=True)
        row = parse(True)
        self.assertEqual(verify(row), [4000, 141600, 0])
        for bad in (dict(row, us=1), dict(row, operations=1), dict(row, histograms=[])):
            with self.assertRaises(ValueError):
                verify(bad)
        data[name+".at8"] = data[name+".at8"].replace(b"80 2\n", b"80 3\n")
        with self.assertRaises(ValueError):
            verify(row)
        with self.assertRaises(ValueError):
            parse(True)

    def test_closed_stream(self):
        data = gzip.compress(b"closed")
        self.assertEqual(range_cost.expand(data), b"closed")
        for bad in (data[:-1], data+data, data+b"x", b"not compressed",
                    gzip.compress(bytes((32 << 20)+1), compresslevel=1)):
            with self.assertRaises((ValueError, zlib.error)):
                range_cost.expand(bad)

    def test_two_registrations_share_stock_only(self):
        self.assertNotEqual(range_cost.PACKET, range_cost.FIXED_PACKET)
        with self.assertRaisesRegex(ValueError, "fixed settings"):
            range_cost.prerequisites(False, True)
        self.assertEqual(range_cost.prerequisites(True, True).keys()-range_cost.FIXED_INPUTS.keys(),
                         {"qualified.json", "qualified-check.json"})
        first = range_cost.INPUTS
        second = range_cost.FIXED_INPUTS
        self.assertEqual({name for name in first if first[name] == second[name]},
                         {"stock.json", "stock-check.json"})
        self.assertEqual(second.keys()-first.keys(), {"initial.json", "initial-check.json"})
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"stock.json").write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "prerequisite"):
                range_cost.qualify(root, fixed=True)

    def test_reject_substitute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"stock.json").write_bytes(b'{"passed":true}')
            with self.assertRaisesRegex(ValueError, "prerequisite"):
                range_cost.qualify(root)
