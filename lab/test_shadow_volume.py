import unittest

from bench.observer import shadow_volume


def fixture():
    pairs = []
    for i in range(6):
        pair = [{"mapped": False}, {"mapped": False}]
        if i:
            pair[i % 2] = dict(mapped=True, relay=dict(live_scans=32), reads=80, hits=4425*32-80,
                               profile=[4]*8+[2]*24, histograms=[[1, 0, 1, 0]]*8+[[0, 1, 0, 0]]*24)
        pairs.append(pair)
    return dict(method="sync", width=32, stream=dict(pairs=pairs))


class VolumeTests(unittest.TestCase):
    def test_completed_prefixes_and_repeated_pages(self):
        result = shadow_volume.volume(fixture(), "stream")
        self.assertEqual((result["first_eight"], result["later"]), (160, 240))
        self.assertEqual((result["ranges"], result["max_pages"]), (200, 3))
        self.assertEqual(result["copy_bytes"], 400*8192)

    def test_partial_or_misplaced_evidence(self):
        for bad in (dict(mapped=False), dict(reads=81), dict(profile=[4]*8),
                    dict(histograms=[[1, 0, 1, 0]]*32), dict(relay=dict(live_scans=31))):
            cell = fixture()
            cell["stream"]["pairs"][1][1].update(bad)
            with self.assertRaises(ValueError):
                shadow_volume.volume(cell, "stream")
        with self.assertRaises(ValueError):
            shadow_volume.describe(dict(cells=[]))

    def test_batch_boundary_and_exact_histogram(self):
        from lab import forward, observer_events
        trace = bytearray()
        log = []
        sizes = []
        for i, label in enumerate(["prepare", "pass0", *(f"pass{n}" for n in range(1, 33)), "answer"]):
            ticket = len(trace)//64+1
            marker = (b"M2\0\0"+label.encode()).ljust(60, b"\0")
            trace.extend(marker+ticket.to_bytes(4, "little"))
            pages = {0:1, 1:1, 2:32, 3:33, 34:1}.get(i, 1)
            for _ in range(pages):
                ticket += 1
                trace.extend(observer_events.RECORD.pack(
                    b"A2", b"E", b"A", *([1]*11), 1, 8192, ticket))
            log.append(f"batch {ticket} {ticket} {ticket} 1 1 2\n")
            sizes.append(pages if 2 <= i < 34 else 0)
        relay = ("".join(log)+f"finish {ticket}\ncpu 1 1\n").encode()
        row = dict(relay=forward.audit(relay, trace), histograms=[[v] for v in sizes[2:-1]])
        self.assertEqual(list(shadow_volume.batches(trace, relay, row)), sizes)
        row["histograms"][0][0] -= 1
        with self.assertRaisesRegex(ValueError, "timed completions"):
            list(shadow_volume.batches(trace, relay, row))
