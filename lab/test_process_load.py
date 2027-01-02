import unittest

from . import process_load as load
from . import test_scheduled_load


class ProcessTests(unittest.TestCase):
    def test_registration(self):
        cases = list(load.schedule())
        self.assertEqual(len(cases), 83)
        rows = [dict(case=c, within=True, pages_s=100, scheduled_ns=[1]*3,
                     offered=[100], service=[100]) for c in cases]
        self.assertTrue(load.decision(rows)["normal"])
        rows[5]["within"] = False
        self.assertFalse(load.decision(rows)["normal"])
        with self.assertRaises(ValueError):
            load.decision(rows[:-1])

    def test_resources(self):
        fixture = test_scheduled_load.ReplayTests()
        fixture.setUp()
        case = (*fixture.case[:-1], "ipc")
        text = fixture.text.replace("8248 140000", "5120 524288")
        worker = [12 << 20, 7 << 20, 2 << 20]
        self.assertTrue(load.replay(case, text, [worker]*2)["within"])
        for bad in ([worker], [[12 << 20, 256 << 20, 5]]*2, [[12 << 20, 1, 5]]*2):
            with self.assertRaises(ValueError):
                load.replay(case, text, bad)
        with self.assertRaises(ValueError):
            load.replay(case, fixture.text, [worker]*2)
