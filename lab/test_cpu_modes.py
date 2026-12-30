import unittest

from . import cpu_modes as cpu, evidence, scan_groups


def samples():
    return [(f"group {100+i*100} {1000000*i} 0 0\n"
             f"backend 9 2 80 {400000000*i} {i} {i+1} {30*i} {10*i}\n"
             f"complete\nboundary {8*i} 100 {101+i*100}\n").encode() for i in range(5)]


class CpuModes(unittest.TestCase):
    def test_integer_differences_and_legacy_separation(self):
        raw = samples()
        result = cpu.read_probe(b"".join(raw), "sync")
        self.assertEqual(result["total"], dict(user_ticks=120, kernel_ticks=40, cpu_ns=1600000000))
        with self.assertRaises(evidence.Invalid):
            scan_groups.series(raw, "sync", [None]*32)

    def test_incomplete_or_inconsistent(self):
        raw = b"".join(samples())
        for bad in [raw[:-1], raw.replace(b" 60 20", b" 60"),
                    raw.replace(b" 60 20", b" 70 10").replace(b" 30 10", b" 29 11"),
                    raw.replace(b" 60 20", b" 63 20"), raw.replace(b" 100 ", b" 250 ")]:
            with self.assertRaises(evidence.Invalid):
                cpu.read_probe(bad, "sync")

    def test_whole_run_bound_does_not_accumulate(self):
        groups = [dict(backend=dict(user_ticks=2, kernel_ticks=3, cpu_ns=45000000)) for _ in range(4)]
        cpu.totals(groups)
        groups[0]["backend"]["cpu_ns"] -= 1
        with self.assertRaises(evidence.Invalid):
            cpu.totals(groups)
