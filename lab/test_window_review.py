import unittest

from . import window_review as w


def fixture(pages=1):
    rows = []
    for block in range(pages):
        for phase in range(1, 5):
            rows.append([phase, 1, 1, 7, block+1, 0, block, 1, 0, 0,
                         int(phase == 4), int(phase == 4), 1, 5, 6, 0])
    return rows


def replay(rows, name="cancel"):
    data = bytearray(w.LIMIT*w.WORD.size)
    data[:4] = len(rows).to_bytes(4, "little")
    for i, row in enumerate(rows, 1):
        w.WORD.pack_into(data, i*w.WORD.size, *row)
    return w.events(data, "sync", name, (5, 6, 0))


class WindowTests(unittest.TestCase):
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
