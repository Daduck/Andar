"""Small independent negative controls for the diagnostic join and decision."""
from pathlib import Path
import tempfile
import unittest

from . import evidence as e, observer, observer_events as ev, pressure


REL = {(1663, 5, 42, 0): (0, 222)}
STEP = "STEP cold\n"
BEGIN = "ANDAR B A 2 7 11 101 1663 5 42 0 0 2 0 0 0\n"
END = "ANDAR E A 2 7 11 109 1663 5 42 0 0 2 1 2 16384\n"


def audit(body):
    return ev.parse((STEP+body).encode(), REL, 16)["cold"]


class ObserverTest(unittest.TestCase):
    def test_worker_and_reuse(self):
        pair = BEGIN+END
        rows = audit(pair+pair.replace(" 11 ", " 12 "))
        self.assertEqual(ev.blocks(rows, REL), [0, 1, 0, 1])
        self.assertTrue(all(worker and not marker for _, worker, marker in rows))

    def test_invalid_identity_and_outcome(self):
        for body in (BEGIN, END, END+BEGIN, BEGIN*2+END, (BEGIN+END)*2, BEGIN+END*2,
                     BEGIN+"STEP warm\n"+END, BEGIN+END.replace(" 11 ", " 12 "),
                     BEGIN+END.replace(" 2 7 ", " 3 7 "), BEGIN+END.replace(" 7 ", " 8 "),
                     BEGIN+END.replace(" 0 0 2 ", " 0 1 2 "), BEGIN+END.replace("16384", "8192"),
                     (BEGIN+END).replace(" 42 ", " 43 "), (BEGIN+END).replace(" 5 ", " 6 "),
                     (BEGIN+END).replace(" 0 0 2 ", " 0 221 2 "), BEGIN+END.replace("1 2 16384", "4 0 0")):
            with self.subTest(body=body), self.assertRaises(e.Invalid):
                audit(body)
        with self.assertRaises(e.Invalid):
            ev.parse((STEP+BEGIN+END).encode(), REL, 1)

    def test_partial(self):
        rows = audit(BEGIN+BEGIN.replace(" B ", " F ")+END.replace("1 2 16384", "2 1 8192"))
        self.assertEqual(ev.blocks(rows, REL), [0])
        tail = [(ev.Event("A", 2, 7, 11+i, 109, 1663, 5, 42, 0, i, 1, 1, 1, 8192),
                 True, False) for i in range(1, 222)]
        def review(events):
            return ev.check_fault("partial", events, REL, 42, "8750175000")
        self.assertEqual(review(rows+tail)["returned"], 222)
        for events in (rows+tail[1:], tail+rows, rows+tail+tail[:1], rows*2+tail):
            with self.assertRaises(e.Invalid):
                review(events)

    def test_advice_returns_nothing(self):
        pair = (BEGIN+END).replace("A 2 7", "P 101 -1").replace("109", "101")
        with self.assertRaises(e.Invalid):
            audit(pair)
        self.assertEqual(ev.blocks(audit(pair.replace("1 2 16384", "1 0 0")), REL), [])

    def test_timing(self):
        base, loss, gain = [100, 4, 1], [115, 4, 1], [90, 4, 1]
        def samples(probe):
            return [[base, base]]+[[base, probe] if i%2 else [probe, base] for i in range(1, 6)]
        self.assertEqual(ev.timing(samples(loss))["verdict"], "diagnostic only")
        self.assertEqual(ev.timing(samples(gain))["band"], [10]*3)
        self.assertEqual(ev.timing(samples([90, 5, 0]))["verdict"], "inconclusive")
        noisy = samples(gain)
        noisy[0] = [base, loss]
        self.assertEqual(ev.timing(noisy)["verdict"], "inconclusive")
        with self.assertRaises(e.Invalid):
            ev.timing(noisy[:-1])

    def test_changed_evidence(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)
            pressure.save(path/"receipt.json", {"sha256": "0"*64})
            (path/"output").write_bytes(b"changed")
            with self.assertRaises(e.Invalid):
                observer.files(path)
        with self.assertRaises(e.Invalid):
            observer.analyze({"cell": b"worker 8 0\n"}, REL, 42, "sync", 8, False)

    def test_incomplete_or_mixed_cache_inputs(self):
        for pages in ([], [list(range(222))]*4, [[0]*222]*5, [list(range(223))]*5):
            with self.assertRaises(e.Invalid):
                observer.replay_cache(None, {}, pages)
