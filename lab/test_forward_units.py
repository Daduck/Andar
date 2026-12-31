"""Shorter admission windows must retain the complete forwarding decision."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import activity, evidence, observer, range_cost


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
