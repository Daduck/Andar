"""Shorter admission windows must retain the complete forwarding decision."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import activity, evidence, forward_units, observer, range_cost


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
