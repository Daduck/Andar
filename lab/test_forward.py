from pathlib import Path
import tempfile
import unittest

from bench.observer.check_cost import packets
from bench.observer.forward_groups import summarize
from . import activity, forward, forward_stop


class ForwardingTests(unittest.TestCase):
    def test_stopped_prefix_requires_one_refusal_and_all_sealed_cells(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            host = root/"host.log"
            nonce = "1"*32
            keys = activity.tickets(nonce, "sync", 8, cost=True)
            valid = "".join(k+" clear 1 80 80 4\n" for k in keys)
            last = next(activity.tickets(nonce, "sync", 128, cost=True))+" busy 1 70 70 5\n"
            host.write_text(valid+last)
            with self.assertRaises(ValueError):
                forward_stop.prefix(root, host, nonce)
            (root/"sync-8").mkdir()
            (root/"sync-8"/"receipt.json").touch()
            self.assertEqual(forward_stop.prefix(root, host, nonce)[1], 1)
            for log in (valid, valid+last+last, valid+last[:-1]):
                host.write_text(log)
                with self.assertRaises(ValueError):
                    forward_stop.prefix(root, host, nonce)
            host.write_text(valid+last)
            with self.assertRaises(ValueError):
                forward_stop.prefix(root, host, "2"*32)
            (root/"pending.json").touch()
            with self.assertRaises(ValueError):
                forward_stop.prefix(root, host, nonce)

    def test_require_progress_per_scan(self):
        marker = b"M2"+bytes(62)
        record = b"A2"+bytes(62)
        trace = marker+marker+(marker+record+record)*32+marker
        log = "".join(f"batch {n} {n} {n} 3 5 10\n" for n in range(5, 99, 3))
        data = (log+"batch 99 99 99 2 4 12\nfinish 99\ncpu 100 8\n").encode()
        row = forward.audit(data, trace)
        self.assertEqual(packets(data, trace), row)
        full = summarize([dict(row, relay_ns=i, peak=i) for i in [3, 5, 1, 4, 2]])
        self.assertEqual((full["relay_ns"], full["peak"], full["records"]), (3, 5, 495))
        with self.assertRaises(ValueError):
            summarize([row]*4)
        self.assertEqual((row["records"], row["live_scans"], row["batches"]), (99, 32, 33))
        self.assertEqual((row["peak"], row["pending"], row["bytes_each_way"]), (5, 0, 6336))
        for bad in (data.replace(b"5 5 5", b"5 5 6"), data.replace(b"5 5 5", b"5 5 4"),
                    data.replace(b"5 5 5", b"5 5 100"), data.replace(b"3 5 10", b"3 5 7"),
                    data.replace(b"finish 99", b"finish 98"), data.replace(b"finish 99\n", b""),
                    data.split(b"\n", 1)[1], b"finish 0\n"+data, data[:-11]):
            for audit in (forward.audit, packets):
                with self.assertRaises(ValueError):
                    audit(bad, trace)

    def test_reject_oversized_packets_and_substitute_binary(self):
        marker = b"M2"+bytes(62)
        trace = marker+marker+bytes(255*64)
        with self.assertRaises(ValueError):
            forward.audit(b"batch 257 257 257 1 1 2\nfinish 257\ncpu 1 1\n", trace, probe=True)
        with self.assertRaises(ValueError):
            forward.prelude(b"ignored", b"wrong")
