import hashlib
import io
import json
from pathlib import Path
import tarfile
import tempfile
import unittest

from bench.observer import check_stock
from . import evidence, exposure, observer, quiet
from .test_exposure import fixture


def sample(profile, first=b"0.125"):
    data = fixture("x", profile, True, 1_000_000)["x.sql"]
    return data.replace(b"0.125", b"99.999", 1).replace(b"0.125", first, 1)


class StockCheckTests(unittest.TestCase):
    def test_exact_boundary_and_warmup(self):
        target = [3319]*32
        left = sample(target)
        right = sample(target, b"0.325")
        pair = check_stock.compare([left, right], target, 3319)
        self.assertEqual(pair["us"], [4000, 4200])
        self.assertEqual(pair["drift"], dict(same_direction=1, groups=[20, 0, 0, 0]))
        self.assertEqual(pair["exposed"], [True, True])
        self.assertTrue(pair["stable"])
        over = sample(target, b"0.326")
        self.assertFalse(check_stock.compare([left, over], target, 3319)["stable"])
        self.assertTrue(check_stock.compare([over, left], target, 3319)["stable"])
        with self.assertRaises(ValueError):
            check_stock.scans(sample(target, b"0.3251"))
        with self.assertRaises(ValueError):
            check_stock.scans(left[:-1])

    def test_swapped_passes_preserve_totals(self):
        target = [3318, 3320]+[4425]*30
        pair = check_stock.compare([sample(target), sample(target[::-1])], target, 3319)
        self.assertTrue(pair["matched"])
        self.assertFalse(pair["same_scans"])
        self.assertEqual(pair["exposed"], [False, False])

    def test_matrix_checks_failures_claims_and_journal(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            target = [4425]*32
            ref = dict(eligible_mib=[16], cells=[])
            cells = []
            for method, width in observer.CELLS:
                folder = root/f"{method}-{width}"
                folder.mkdir()
                profiles = {p: dict(profile=target) for p in exposure.PROFILES}
                ref["cells"].append(dict(method=method, width=width, buffers={"16": profiles}))
                cell = dict(method=method, width=width, stream=[], cold=[])
                cells.append(cell)
                path = folder/"output"
                with tarfile.open(path, "w") as archive:
                    def add(name, raw):
                        entry = tarfile.TarInfo(name)
                        entry.size = len(raw)
                        archive.addfile(entry, io.BytesIO(raw))

                    add("stage", b"million-stock\n")
                    for p in exposure.PROFILES:
                        for i in range(3):
                            bad = (method, width, p, i) == ("worker", 128, "cold", 2)
                            add(f"{p}-{i}-0.sql", sample(target))
                            add(f"{p}-{i}-1.sql", sample(target, b"0.326" if bad else b"0.125"))
                            left = dict(us=4000, reads=32*4425, hits=0, exposed=True, profile=target)
                            cell[p].append(quiet.comparison(left, dict(left, us=4201 if bad else 4000)))
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                (folder/"receipt.json").write_text(json.dumps(dict(sha256=digest)))
            request = dict(stage="million-stock", width_report=evidence.digest(ref))
            (root/"request.json").write_text(json.dumps(request))
            result = exposure.stock_result(cells, ref)
            audit = check_stock.check(root, result, ref, details=True)
            self.assertEqual((audit["scans"], audit["unstable"], audit["passed"]), (1536, 1, False))
            self.assertEqual(len(audit["details"]), 24)
            self.assertEqual(audit["details"][-1]["drift"]["groups"], [20.1, 0, 0, 0])
            with self.assertRaisesRegex(ValueError, "verdict"):
                check_stock.check(root, dict(result, passed=True), ref)
            with self.assertRaisesRegex(ValueError, "reference"):
                check_stock.check(root, result, dict(ref, cells=ref["cells"][::-1]))
            with path.open("ab") as out:
                out.write(b"changed")
            with self.assertRaisesRegex(ValueError, "journal"):
                check_stock.check(root, result, ref)
