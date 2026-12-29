import unittest

from . import evidence, io_study as lab


def rows():
    return [dict(before=[0], after=[(96 if flag else 0)*lab.MIB], direct=flag)
            for flag in [False, False, False, True, True, False, False, True, True, False, False, True]]


class GuestTests(unittest.TestCase):
    def test_width_has_two_direct_arms(self):
        obs = rows()
        for r in obs:
            length = (68 if r["direct"] else 96)*lab.MIB
            r.update(direct=True, requested=length, after=[length])
        self.assertEqual(lab.compare(obs, 0, True)["verdict"], "512 bytes")
        for r in obs:
            r["after"] = [96*lab.MIB]
        self.assertEqual(lab.compare(obs, 0, True)["verdict"], "inconclusive")

    def test_order_and_zero_reference(self):
        cell = lab.compare(rows(), 0)
        self.assertEqual(cell["verdict"], "buffered")
        self.assertEqual(cell["changes"], [None]*5)
        self.assertEqual(cell["deltas"], [-96*lab.MIB]*5)

    def test_missing_noise_and_silent_fallback(self):
        obs = rows()
        obs[0]["after"] = [None]
        self.assertEqual(lab.compare(obs, 0)["verdict"], "unavailable")
        obs[0]["after"] = [96*lab.MIB]
        self.assertEqual(lab.compare(obs, 0)["verdict"], "inconclusive")
        obs[3]["after"] = [1]
        self.assertEqual(lab.compare(obs, 0)["verdict"], "review direct")
        obs[3]["after"] = [-1]
        with self.assertRaises(evidence.Invalid):
            lab.compare(obs, 0)
