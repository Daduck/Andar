import unittest

from . import shadow_capacity as model


class CapacityTests(unittest.TestCase):
    def test_refusal_still_advances_release(self):
        for policy in ("fixed", "exact"):
            r = model.simulate([(bytes([16]*9), None)], 32, 8, policy)
            self.assertEqual((r["refused"], r["lost"], r["area"]), (6, 96, 272))

    def test_scans_and_partitions(self):
        one = bytes([1]*40)
        r = model.simulate([(one, None)]*2, 32, 64, "exact")
        self.assertEqual((r["refused"], r["peak"]), (16, 32))
        r = model.simulate([(one, bytes(40))], 32, 64, "split", partitions=4)
        self.assertEqual((r["refused"], r["peak"]), (32, 8))
        for bad in (b"", bytes([0]), bytes([17])):
            with self.assertRaises(ValueError):
                model.simulate([(bad, None)], 32, 8, "fixed")

    def test_mixed_traffic_against_explicit_expiry(self):
        for depth in (1, 4, 16):
            widths, owners = model.synthetic(701, depth, True)
            for horizon in (8, 64, 128):
                row = model.simulate([(widths, owners)], 512, horizon, "split", partitions=depth)
                active = []
                lost = refused = area = 0
                for pos, (width, owner) in enumerate(zip(widths, owners, strict=True)):
                    active = [item for item in active if item[0] > pos]
                    if width + sum(n for _, n, who in active if who == owner) > 512//depth:
                        lost += width
                        refused += 1
                    else:
                        active.append((pos+horizon, width, owner))
                    area += sum(n for _, n, _ in active)
                self.assertEqual((row["refused"], row["lost"], row["area"]), (refused, lost, area))

    def test_selection_and_tie_breaks(self):
        rows = [model.simulate([(bytes([1]), None)], p, h, k)
                for p in model.CAPS for h in (8, 64) for k in ("fixed", "exact")]
        self.assertEqual(model.select(rows), dict(lost=0, pages=32, policy="fixed"))
        rows[0]["lost"] = 1
        self.assertEqual(model.select(rows)["policy"], "exact")
        with self.assertRaises(ValueError):
            model.select(rows[:-1])
