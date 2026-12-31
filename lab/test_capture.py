import io
import tarfile
import unittest

from . import capture, evidence as e, frozen, observer, observer_events as ev


def record(phase, ticket):
    outcome = (0, 0, 0) if phase == b"B" else (1, 1, 8192)
    return ev.RECORD.pack(b"A1", phase, b"A", 7, 42, 2**40, 100 if phase == b"B" else 101,
                          1663, 5, 123, 0, 0, 1, *outcome, ticket)


class CaptureTests(unittest.TestCase):
    marker = b"STEP cold\n"
    pair = record(b"B", 2) + record(b"E", 1)
    count = (2).to_bytes(4, "little")

    def test_append_order_is_independent_of_tickets(self):
        self.assertEqual(ev.RECORD.size, 64)
        text, total = ev.decode(self.marker+self.pair+b"STEP warm\n", self.count)
        groups = ev.parse(text, {(1663, 5, 123, 0): (0, 1)}, 1)
        self.assertEqual(total, 2)
        self.assertEqual(groups["warm"], [])
        row, other, fault = groups["cold"][0]
        self.assertTrue(other)
        self.assertFalse(fault)
        self.assertEqual((row.generation, row.pid), (2**40, 101))
        with self.assertRaises(e.Invalid):
            ev.parse(ev.decode(self.marker+record(b"B", 1), b"\1\0\0\0")[0],
                     {(1663, 5, 123, 0): (0, 1)}, 1)

    def test_mapped_reservation_and_publication(self):
        marker = b"M2\0\0cold".ljust(60, b"\0") + (1).to_bytes(4, "little")
        begin = record(b"B", 2).replace(b"A1", b"A2")
        end = record(b"E", 3).replace(b"A1", b"A2")
        raw = marker+begin+end
        count = (3).to_bytes(4, "little")
        self.assertEqual(ev.decode_mapped(raw, count), ev.decode(self.marker+self.pair, self.count))
        for bad in (raw[:-1], marker+end+begin, marker+begin+bytes(64),
                    raw.replace(b"M2", b"A2"), raw.replace(b"A2", b"A1"),
                    raw.replace(b"cold", b"c\0ld")):
            with self.assertRaises(e.Invalid):
                ev.decode_mapped(bad, count)
        with self.assertRaises(e.Invalid):
            ev.decode_mapped(raw, (2).to_bytes(4, "little"))

    def test_signed_and_unsigned_fields(self):
        raw = ev.RECORD.pack(b"A1", b"E", b"S", 10, -1, 2**64-1, 10, 1663, 5,
                             2**32-1, 0, 2**31, 1, 4, 0, -5, 1)
        line, _ = ev.decode(raw, (1).to_bytes(4, "little"))
        self.assertEqual(line, b"ANDAR E S 10 -1 18446744073709551615 10 1663 5 "
                               b"4294967295 0 2147483648 1 4 0 -5\n")

    def test_missing_pair_truncation_and_duplicate_ticket(self):
        for raw in (b"", self.pair[:-1], self.pair+b"?", self.pair+b"STEP warm",
                    self.pair.replace(b"A1", b"A2"), self.pair[:64]*2,
                    record(b"B", 0)+record(b"E", 1), record(b"B", 3)+record(b"E", 1)):
            with self.subTest(raw=raw[:5]), self.assertRaises(e.Invalid):
                ev.decode(self.marker+raw, self.count)
        with self.assertRaises(e.Invalid):
            ev.decode(self.marker+self.pair, (4).to_bytes(4, "little"))
        with self.assertRaises(e.Invalid):
            ev.decode_cell({"scan.events": self.marker+self.pair})

    def test_no_candidate_timing(self):
        for smoke, stock in ((False, False), (True, True)):
            with self.assertRaises(e.Invalid):
                observer.launch(None, "sync", 8, smoke, None, binary=True, stock_only=stock)

    def test_require_the_original_stock_and_a_new_candidate(self):
        def packet(stock, observed):
            output = io.BytesIO()
            files = {"local/bin/postgres": stock, "local/bin/observed": observed}
            builds = [frozen.sha(body)+"  "+name for name, body in files.items()]
            files.update(builds="\n".join(builds).encode(), capture=b"A1\n")
            with tarfile.open(fileobj=output, mode="w") as archive:
                for name, body in files.items():
                    info = tarfile.TarInfo(name)
                    info.size = len(body)
                    archive.addfile(info, io.BytesIO(body))
            return output.getvalue(), builds

        _, builds = packet(b"stock", b"text")
        prior = dict(builds=builds)
        candidate, expected = packet(b"stock", b"binary")
        self.assertEqual(capture.inspect_packet(candidate, prior)["builds"], expected)
        for stock, observed in ((b"other", b"binary"), (b"stock", b"text"), (b"stock", b"stock")):
            with self.assertRaises(e.Invalid):
                capture.inspect_packet(packet(stock, observed)[0], prior)
