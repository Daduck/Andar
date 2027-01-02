import unittest

from . import window


def fixture(duration=6000, idle_pct=90, **changes):
    rows = [f"window-v1 {duration} 10"]
    for ms in range(0, duration+1, 200):
        row = dict(idle=600, ms=ms, free=900+idle_pct*ms//10, total=1000+10*ms, ram=12000,
                   disk=-1, starts=1, exits=2, cpu=100*ms, cost=2000, kinds="-")
        if ms == duration:
            row.update(changes)
        rows.append(" ".join(map(str, row.values())))
    return ("\r\n".join(rows)+"\r\n").encode()


class WindowTests(unittest.TestCase):
    def test_duration_and_cost(self):
        report = window.audit(fixture(600000), 10)
        self.assertTrue(report["passed"])
        self.assertEqual(report["samples"], 3001)
        self.assertEqual(report["disk_unknown"], 3001)
        self.assertEqual(report["peak_cpu_pct"], 10)
        self.assertEqual(report["observer_cpu_us"], 60000000)

    def test_refusals(self):
        for fields, reason in [(dict(idle=599), "activity"), (dict(ram=11775), "memory"),
                               (dict(ms=6301), "gap"), (dict(cpu=1500001), "observer"),
                               (dict(kinds="andar,build"), "build")]:
            result = window.audit(fixture(**fields), 10, True)
            self.assertFalse(result["passed"])
            self.assertIn(reason, result["refused"])
        self.assertEqual(window.audit(fixture(idle_pct=75), 10, True)["refused"], ["cpu"])

    def test_identity_privacy_and_sticky_refusal(self):
        raw = fixture()
        with self.assertRaises(ValueError):
            window.audit(raw, 10)
        for data in (raw[:-1], raw[:-80]+b"\n", raw.replace(b" 10\r", b" 1\r"),
                     fixture(kinds="private.exe"), fixture(ms=4), fixture(total=0),
                     raw.replace(b"600 200 ", b"500 200 "), raw+raw):
            with self.assertRaises(ValueError):
                window.audit(data, 10, True)
