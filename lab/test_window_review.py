import unittest

from . import window_review as w


def fixture(pages=1):
    rows = []
    for block in range(pages):
        for phase in range(1, 5):
            rows.append([phase, 1, 1, 7, block+1, 0, block, 1, 0, 0,
                         int(phase == 4), int(phase == 4), 1, 5, 6, 0])
    return rows


def replay(rows, name="cancel", prefixes=None):
    data = bytearray(w.LIMIT*w.WORD.size)
    data[:4] = len(rows).to_bytes(4, "little")
    for i, row in enumerate(rows, 1):
        w.WORD.pack_into(data, i*w.WORD.size, *row)
    return w.events(data, "sync", name, (5, 6, 0), prefixes=prefixes)


class WindowTests(unittest.TestCase):
    def test_no_provisional_prefix_after_invalid_second_page(self):
        rows = fixture(2)
        prefixes = []
        rows[5][9] = 3
        with self.assertRaises(ValueError):
            replay(rows, prefixes=prefixes)
        self.assertEqual(prefixes, [])
        replay(fixture(2), prefixes=prefixes)
        self.assertEqual([row[-1] for row in prefixes], [1, 1])

    def test_transaction_receipt(self):
        rows = ["role denied 6", "commit 1", "duplicate 0", "aborted 1", "rolled_seal 1",
                "replayed_seal 0", "lost_lock 0", "superseded 0", "current 1", "other_tx 0",
                "early_cleanup 0", "invalid consumed 6", "cancel blocked 3 retained 2",
                "crash blocked 3 retained 2", "frozen snapshots equal", "owner_issue 0",
                "switched_issue 0", "7", "owner_hint 0", "owner changed", "pending 0",
                "final 2 35350"]
        self.assertFalse(w.seal(rows, True)["live"])
        for name in ("duplicate", "replayed_seal", "lost_lock", "owner_issue",
                     "switched_issue", "owner_hint", "pending"):
            with self.subTest(field=name), self.assertRaises(ValueError):
                w.seal([name+" 1" if s == name+" 0" else s for s in rows], True)
        with self.assertRaises(ValueError):
            w.seal(rows, False)

    def test_source_loss_ledger(self):
        lines = ["read plain "+"a"*64+" "+"b"*64, "read frozen "+"b"*64+" "+"b"*64]
        lines.extend("blocked "+sql for sql in (
            "UPDATE tiny SET v=0", "TRUNCATE tiny", "VACUUM tiny", "VACUUM FULL tiny",
            "ALTER TABLE tiny ADD COLUMN extra int", "SELECT * FROM tiny FOR UPDATE",
            "ALTER TABLE tiny ALTER COLUMN v TYPE bigint"))
        for name in ("commit", "rollback", "subabort", "retained", "promoted", "cancel",
                     "terminate_copy", "terminate_compare", "crash"):
            lines.append(f"release {name} 35351 {int(name in ('commit', 'retained', 'promoted'))}")
        lines.extend(["address rewrite truncate refill", "auto blocked", "auto completed",
                      "discard copy 5 0", "discard compare 512 62"])
        self.assertEqual(w.lifetime(iter(lines), True)["discarded"]["copy"], [5, 0])
        for i, bad in ((-1, "discard compare 5 2"), (-2, "discard copy 4 0"),
                       (-6, "release crash 35351 1"), (-1, "discard compare 512 0")):
            altered = lines.copy()
            altered[i] = bad
            with self.assertRaises(ValueError):
                w.lifetime(iter(altered), True)

    def test_reuse(self):
        result = replay(fixture(222), "enabled")
        self.assertEqual((result["handles"], result["eligible"]), (1, 222))
        rows = fixture(2)
        for row in rows[4:]:
            row[4] = 1
        with self.assertRaises(ValueError):
            replay(rows)

    def test_reject_ambiguous_events(self):
        # Wrong generation, process, offset, failed verification, invalid buffer,
        # missing critical section, dirty release, stale locator or terminal count.
        for index, field, value in ((1, 4, 2), (1, 2, 4), (1, 8, 1), (1, 9, 3),
                                    (1, 9, 16), (1, 12, 0), (2, 9, 1), (2, 14, 3),
                                    (3, 11, 0)):
            rows = fixture()
            rows[index][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                replay(rows)
        rows = fixture()
        for bad in (rows[:-1], rows[:1]+rows, [rows[i] for i in [0, 2, 1, 3]], rows[1:]):
            with self.assertRaises(ValueError):
                replay(bad)

    def test_invalid_page_is_ineligible(self):
        rows = fixture()
        rows[1][9], rows[2][9], rows[3][10] = 3, 1, 4
        self.assertEqual(replay(rows, "corrupt")["eligible"], 0)
        with self.assertRaises(ValueError):
            replay(rows)

    def test_challenges(self):
        rows = [item for name in ("share", "exclusive") for item in
                [name, "a"*64, "blocked UPDATE tiny SET v=0", "blocked TRUNCATE tiny",
                 "blocked VACUUM tiny", "blocked VACUUM FULL tiny", "row blocked",
                 "35350", "a"*64, "35351"]]
        self.assertFalse(w.locks(iter(rows), True)["share"]["changed"])
        for i in (0, 3, 5, 6, 8, 9):
            with self.assertRaises((ValueError, StopIteration)):
                w.locks(iter(rows[:i]+rows[i+1:]), True)

    def test_off(self):
        self.assertEqual(replay([], "off"), {"records": 0})
        with self.assertRaises(ValueError):
            replay(fixture(), "off")
