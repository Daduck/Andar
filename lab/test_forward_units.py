"""Shorter admission windows must retain the complete forwarding decision."""
from copy import deepcopy
from io import BytesIO
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from bench.observer import check_cost
from . import activity, evidence, forward, forward_units, frozen, observer, pressure, range_cost
from .test_range_cost import scan_files


def part(unit, index, attempt=1):
    return range_cost.unit_identity(unit, attempt, dict(guest="a"*64, boot=f"{index+1:064x}"))


class UnitTests(unittest.TestCase):
    def test_schedule_and_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            host = Path(tmp)/"host.log"
            for method, width in observer.CELLS:
                unit = f"{method}-{width}"
                self.assertEqual(activity.schedule(True, unit), [(method, width)])
                rows = list(activity.tickets("1"*32, method, width, cost=True))
                host.write_text("".join(f"{r} clear 1 4 4 0\n" for r in rows[:-1])+
                                f"{rows[-1]} active 1 4 4 0\n")
                result = activity.diagnose(host, unit=unit, cost=True)
                self.assertEqual((result["completed"], result["state"]), (23, "active"))
                with self.assertRaises(ValueError):
                    activity.diagnose(host, unit=unit, cost=False)
        for unit in ["", "sync-16", "worker", "sync-08"]:
            with self.assertRaises(ValueError):
                activity.schedule(True, unit)

    def test_unit_cannot_qualify_by_itself(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ref = root/"reference"
            ref.mkdir()
            build = {"revision": "4"*40}
            proof = {"delay": 1}
            prior = {"cells": list(range(4))}
            reference = dict(cells=list(range(4)), eligible_mib=[16])
            host = root/"host.log"
            host.write_bytes(b"receipts\n")
            unit = part("worker-128", 3)
            request = dict(build=build, nonce="b"*32, reference=evidence.digest(reference),
                           prerequisites=range_cost.FORWARD_INPUTS, relay=range_cost.forward.RELAY,
                           controls=evidence.digest(proof), unit=unit)
            for path in (root, ref):
                range_cost.pressure.save(path/"build.json", build)
            range_cost.pressure.save(ref/"request.json",
                                     dict(candidate=dict(packet=range_cost.FIXED_PACKET, builds=[])))
            range_cost.pressure.save(root/"request.json", request)
            with (patch.object(range_cost, "qualify", return_value=prior),
                  patch.object(range_cost.exposure, "study", return_value=reference),
                  patch("bench.observer.check_widths.check", return_value=reference),
                  patch.object(range_cost.forward, "controls", return_value=proof),
                  patch.object(range_cost, "cell", return_value=({"generation": 1}, host.read_bytes())) as cell):
                options = dict(host=host, fixed=True, forwarding=True, unit="worker-128", attempt=1)
                result = range_cost.study(root, root, **options)
                self.assertNotIn("passed", result)
                self.assertEqual(result["unit"], unit)
                self.assertEqual(cell.call_args.args[-2:], (3, 3))
                for bad in [dict(attempt=None), dict(attempt=2), dict(unit="sync-8"),
                            dict(forwarding=False), dict(unit=None, attempt=None)]:
                    with self.assertRaises(ValueError):
                        range_cost.study(root, root, **(options | bad))
                cell.assert_called_once()

    def test_require_complete_distinct_inputs_and_keep_bad_costs(self):
        def profile():
            relay = dict(records=100, bytes_each_way=6400, batches=32, live_scans=32, copy_ns=1,
                         echo_ns=2, pending=1, peak=32, longest_echo_ns=1, max_residence_ns=4,
                         relay_ns=3, peer_us=1)
            pairs = [[dict(relay=relay) if i and i % 2 == side else {} for side in range(2)]
                     for i in range(6)]
            return dict(cost=dict(verdict="within budget"), pairs=pairs)

        history, reports = [], []
        for i, (method, width) in enumerate(observer.CELLS):
            record = dict(unit=part(f"{method}-{width}", i), nonce=str(i), build={"v": 1},
                          reference=str(i))
            history.append([record])
            cell = dict(method=method, width=width, activity={"members": 24}, generation=i,
                        stream=profile(), cold=profile())
            reports.append(dict(record, cells=[cell]))
        result = forward_units.combine(history, reports)
        self.assertTrue(result["passed"])
        self.assertEqual(len(result["transport"]), 8)
        observed, current = deepcopy((history, reports))
        for rows, report in zip(observed, current, strict=True):
            row, = rows
            unit = row["unit"]
            unit.update(study=range_cost.CONFIRMATION, validation=range_cost.VALIDATION,
                        window="c"*64, arm="B")
            row.update(window=dict(sha256=unit["window"], passed=True), mhz=[None]*72,
                       load=dict(refused=[]))
        self.assertTrue(forward_units.combine(observed, current, confirmation=True)["passed"])
        with self.assertRaises(ValueError):
            forward_units.combine(observed, current)
        for key, bad in [("validation", "0"*64), ("arm", "A"), ("window", "d"*64)]:
            with patch.dict(observed[0][0]["unit"], {key:bad}), self.assertRaises(ValueError):
                forward_units.combine(observed, current, confirmation=True)
        with patch.dict(observed[0][0], {"mhz":[]}), self.assertRaises(ValueError):
            forward_units.combine(observed, current, confirmation=True)
        with patch.dict(observed[0][0], {"stop":"busy"}), self.assertRaisesRegex(ValueError, "refused"):
            forward_units.combine(observed, current, confirmation=True)
        with self.assertRaises(ValueError):
            forward_units.combine(history, reports, rehearsal=True)
        simulated, copies = deepcopy((history, reports))
        for rows, report in zip(simulated, copies, strict=True):
            rows[0]["nonce"] = report["nonce"] = "0"*32
            rows[0]["unit"]["study"] = "local-rehearsal"
        with self.assertRaises(ValueError):
            forward_units.combine(simulated, copies)
        dry = forward_units.combine(simulated, copies, rehearsal=True)
        self.assertTrue(dry["rehearsal"])
        self.assertNotIn("passed", dry)
        reports[-1]["cells"][0]["cold"]["cost"]["verdict"] = "diagnostic only"
        self.assertFalse(forward_units.combine(history, reports)["passed"])
        for bad in [reports[:3], reports[::-1], reports+[reports[0]]]:
            with self.assertRaises(ValueError):
                forward_units.combine(history, bad)
        for key in ["guest", "boot", "nonce", "reference", "build", "generation"]:
            broken = deepcopy((history, reports))
            first, _, _, last = broken[0]
            if key == "guest":
                last[0]["unit"]["guest"] = "b"*64
            elif key == "boot":
                last[0]["unit"][key] = first[0]["unit"][key]
            elif key == "generation":
                broken[1][-1]["cells"][0][key] = 0
            elif key == "build":
                last[0]["build"]["v"] = 2
            else:
                last[0][key] = first[0][key]
            with self.assertRaises(ValueError):
                forward_units.combine(*broken)

    def test_no_replacement_without_a_refusal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            name = "sync-8"
            for number in [1, 2]:
                path = root/str(number)
                trial = path/"runs"/"trial"
                trial.mkdir(parents=True)
                nonce = str(number)*32
                unit = part(name, number, number)
                req = dict(nonce=nonce, unit=unit, build={}, reference="ref",
                           prerequisites=range_cost.FORWARD_INPUTS, relay=range_cost.forward.RELAY)
                range_cost.pressure.save(trial/"request.json", req)
                range_cost.pressure.save(trial/"build.json", {})
                (path/"host.log").write_text(f"{nonce}:sync-8-stream-0-0:open clear 1 4 4 1\n")
            first = root/"1"/"host.log"
            with self.assertRaises(ValueError):
                forward_units.attempts(root, name)
            first.write_text(first.read_text().replace("clear", "busy"))
            self.assertEqual(forward_units.attempts(root, name)[0]["stop"]["state"], "busy")
            (root/"1"/"runs"/"trial"/"pending.json").touch()
            with self.assertRaises(ValueError):
                forward_units.attempts(root, name)
            (root/"3").mkdir()
            with self.assertRaises(ValueError):
                forward_units.attempts(root, name)

    def test_confirmation_scope_and_intervals(self):
        for bad in ("", "f"*63, "g"*64):
            with self.assertRaises(ValueError):
                range_cost.unit_identity("sync-8", 1, part("sync-8", 0), window_sha=bad)
        with self.assertRaisesRegex(ValueError, "confirmation scope"):
            range_cost.study(None, None, fixed=True, forwarding=True, host=True, window_sha="1"*64)
        for bad in ("A 1700000002.000000", "B 1700000001.999999", "B 1700000003.000000"):
            arm, end = bad.split()
            with self.assertRaises(ValueError):
                check_cost.pause(f"x {arm} 1700000000.000000 {end}", "x", {"delay_us":2000000})

    def test_primary_and_independent_unit_journals(self):
        self.journals(False)
        self.journals(True)

    def journals(self, confirmation):
        # Exercise both real journal parsers. Synthetic pages have no live cluster or reader.
        nonce = "f"*32
        target = [4425]*32
        log = "".join(f"{key} clear 1 4 4 1\n" for key in
                      activity.tickets(nonce, "sync", 128, cost=True)).encode()
        files = {"activity": log, "builds": b"test\n", "setup.events": b"", "export.tar": b"",
                 "stage": b"mapped-cost\n", "cell": b"sync 128 1\n"}
        if confirmation:
            files["restarts"] = "".join(
                f"{profile}-{i}-{side} B 1700000000.000000 1700000002.000001\n"
                for profile in ("stream", "cold") for i in range(6) for side in range(2)).encode()
        templates = [scan_files("x", target, mapped=mapped) for mapped in (False, True)]
        count = int.from_bytes(templates[1]["x.count"], "little")
        ends = [*range(128, count, 128), count]
        templates[1]["x.exit"] = b"0\n"
        templates[1]["x.relay"] = ("".join(f"batch {n} {n} {n} 3 4 8\n" for n in ends)
                                    +f"finish {count}\ncpu 1000 10\n").encode()
        stock = dict(method="sync", width=128)
        reference = dict(stock, buffers={"16": {}})
        for profile in ("stream", "cold"):
            stock[profile] = [dict(members=[dict(profile=target)]*2)]*3
            reference["buffers"]["16"][profile] = dict(profile=target)
            for i in range(6):
                for side in range(2):
                    sample = templates[i > 0 and i % 2 == side]
                    files.update({f"{profile}-{i}-{side}"+k[1:]: v for k, v in sample.items()})
        meta = dict(generation=7, heap=4425, index=1, manifest=dict(
            mapping={"fixture": "base/5/12", "fixture_pkey": "base/5/13"},
            offsets={"fixture.bin": 0, "fixture_pkey.bin": 4425}))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            host, path = root/"host.log", root/"sync-128"
            path.mkdir()
            host.write_bytes(log)
            with tarfile.open(path/"output", "w:") as archive:
                for key, raw in files.items():
                    info = tarfile.TarInfo(key)
                    info.size = len(raw)
                    archive.addfile(info, BytesIO(raw))
            pressure.save(path/"receipt.json", dict(sha256=evidence.file_hash([path/"output"])))
            with (patch.object(frozen, "unpack"), patch.object(frozen, "oracle"),
                  patch.object(frozen, "inspect", return_value=(meta, b"", b""))):
                cell, receipts = range_cost.cell(path, "sync", 128, nonce, ["test"], reference,
                                                 stock, forwarding=True, confirmation=confirmation)
            self.assertEqual(receipts, log)
            request = dict(nonce=nonce, unit=part("sync-128", 1), relay=forward.RELAY)
            if confirmation:
                request["unit"] = range_cost.unit_identity(
                    "sync-128", 1, request["unit"], window_sha="b"*64)
            report = dict(request, cells=[cell], controls={})
            pressure.save(root/"request.json", dict(request, controls=evidence.digest({})))
            refs = dict(cells=[{}, reference, {}, {}])
            with patch.object(check_cost, "controls", return_value={}):
                checked = check_cost.check(root, report, refs, host)
                self.assertEqual((checked["scans"], checked["receipts"]), (768, 72))
                self.assertNotIn("passed", checked)
                if confirmation:
                    for side in (0, 1):
                        sample = cell["cold"]["pairs"][1][side]
                        self.assertEqual(sample["delay_us"], 2000001)
                        with patch.dict(sample, delay_us=2000002), self.assertRaisesRegex(ValueError, "pause"):
                            check_cost.check(root, report, refs, host)
                cell["cold"]["pairs"][1][1]["relay"]["records"] -= 1
                with self.assertRaisesRegex(ValueError, "echoes"):
                    check_cost.check(root, report, refs, host)
