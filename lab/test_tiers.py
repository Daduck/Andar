import unittest

from . import tiers as t


def oracle(ram, disk, case, seed, policy):
    """Slow independent list LRU with explicit access order and byte totals."""
    a, b, seen = [], [], []
    source = hits = reads = writes = hot = 0
    factor, passes = t.CASES[case]
    length = factor*ram//2
    for _ in range(passes):
        for i in range(length):
            for is_hot, key in [(True, (seed+i) % (ram//8)),
                                (False, ram//8 + (17*seed+i) % length)]:
                if key in a:
                    hits += t.SIZE
                    a.remove(key)
                    a.insert(0, key)
                    continue
                keep = is_hot or policy == "all"
                if not is_hot and policy == "second":
                    if key in seen:
                        keep = True
                        seen.remove(key)
                    seen.insert(0, key)
                    del seen[2*ram:]
                if key in b:
                    reads += t.SIZE
                    b.remove(key)
                    b.insert(0, key)
                else:
                    source += t.SIZE
                    hot += t.SIZE if is_hot else 0
                    if keep and disk:
                        writes += t.SIZE
                        b.insert(0, key)
                        del b[disk:]
                if keep:
                    a.insert(0, key)
                    del a[ram:]
    return dict(source=source, hot=hot, writes=writes, reads=reads, ram_hits=hits,
                duplicates=sum(t.SIZE for key in a if key in b), history=len(seen)*t.GROUP*64,
                amplification=writes/source)


class Tiers(unittest.TestCase):
    def test_exact_lru_with_and_without_disk(self):
        for case in t.CASES:
            for disk in (0, 27, 38):
                for policy in ("all", "bypass", "second"):
                    for seed in (43, 47):
                        args = (17, disk, case, seed, policy)
                        self.assertEqual(t.simulate(*args), oracle(*args))

    def test_budget(self):
        for size in t.BUDGETS:
            cap = t.capacity(size)
            self.assertEqual(cap["disk"]*t.SIZE, size*2*t.MIB)
            self.assertEqual(cap["metadata"]+cap["ram"]*t.SIZE+cap["scratch"]+cap["unused"],
                             size*t.MIB)

    def test_fixed_population(self):
        from .fixed_tiers import compare
        # Both tenants fit at 8 MiB. Two passes touch 32 groups but only ten distinct.
        small = compare(8, hot=2, scan=8)
        self.assertEqual(small["direct"], 32*t.SIZE)
        all_rows, bypass, second = small["rows"]
        for arm in ("ram", "tier"):
            self.assertEqual(all_rows[arm]["source"], 10*t.SIZE)
            self.assertEqual(bypass[arm]["source"], 18*t.SIZE)
            self.assertEqual(second[arm]["source"], 18*t.SIZE)
        self.assertEqual(second["tier"]["writes"], 10*t.SIZE)
        # One pass around 24 interleaved groups exceeds RAM but fits disk.
        larger = compare(8, hot=12, scan=12)["rows"][0]
        self.assertEqual(larger["ram"]["source"], 48*t.SIZE)
        self.assertEqual(larger["tier"]["source"], 24*t.SIZE)
        self.assertEqual(larger["tier"]["hot"], 12*t.SIZE)
