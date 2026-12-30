import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from bench.observer import check_stock
from . import capture, evidence, exposure, isolated, observer, pressure, scheduler


START = (b"group 100 130 0 0\nbackend 21 9 88 100 12 3\n"
         b"worker 10 9 77 30 1 4\nworker 11 9 77 5 0 1\ncomplete\n")
END = (b"group 102 170 1 5\nbackend 21 9 88 110 17 4\n"
       b"worker 11 9 77 5 0 1\nworker 10 9 77 40 1 6\ncomplete\n")


class SchedulerTests(unittest.TestCase):
    def test_growth_only_keeps_uninterrupted_backend_in_rejected_replay(self):
        extra = END.replace(b"complete", b"worker 13 9 101 4 0 1\ncomplete")
        with self.assertRaisesRegex(evidence.Invalid, "task change"):
            scheduler.interval(START, extra, "worker")
        with self.assertRaises(ValueError):
            check_stock.schedule([START, extra], "worker")
        partial = scheduler.interval(START, extra, "worker", diagnose_growth=True)
        self.assertIsNone(partial["workers"])
        self.assertEqual(partial["worker_counts"], [2, 3])
        self.assertEqual(partial["backend"]["queue_ns"], 5)
        self.assertEqual(partial, check_stock.schedule([START, extra], "worker", rejected=True))
        for bad in (extra.replace(b" 88 ", b" 89 "), extra.replace(b"worker 11", b"worker 12"),
                    extra.replace(b"21 9", b"22 9"), extra.replace(b" 110 ", b" 90 ")):
            with self.assertRaises(evidence.Invalid):
                scheduler.interval(START, bad, "worker", diagnose_growth=True)
            with self.assertRaises(ValueError):
                check_stock.schedule([START, bad], "worker", rejected=True)
        with self.assertRaisesRegex(evidence.Invalid, "offline"):
            exposure.study(None, None, "scheduler", Path("unused"), diagnose_growth=True)
        with self.assertRaisesRegex(evidence.Invalid, "offline"):
            exposure.study(None, None, "guarded-stock", diagnose_growth=True)

    def test_preflight_requires_queue_movement_and_checked_packet(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build = dict(image=pressure.IMAGE)
            pressure.save(root/"build.json", build)
            pressure.save(root/"request.json", dict(build=build, original={}, candidate={"ok": 1}))
            packet = root/"test.tar"
            packet.write_bytes(b"fixture")
            with patch.object(isolated, "prepare"), patch.object(isolated, "execute") as run, \
                    patch.object(capture, "inspect_packet", return_value={}) as inspect:
                with self.assertRaisesRegex(evidence.Invalid, "packet"):
                    scheduler.probe(root, root, packet)
                run.assert_not_called()
                inspect.return_value = {"ok": 1}
                (root/"output").write_bytes(START+END.replace(b" 17 ", b" 12 "))
                with self.assertRaisesRegex(evidence.Invalid, "queue movement"):
                    scheduler.probe(root, root, packet)
                (root/"output").write_bytes(START+END)
                self.assertEqual(scheduler.probe(root, root, packet)["backend"]["queue_ns"], 5)
                self.assertNotIn("EXPLAIN", run.call_args.args[3])

    def test_worker_order_and_idle_worker(self):
        row = scheduler.interval(START, END, "worker")
        self.assertEqual(row, check_stock.schedule([START, END], "worker"))
        self.assertEqual(row["backend"], dict(cpu_ns=10, queue_ns=5, slices=1))
        self.assertEqual([w["cpu_ns"] for w in row["workers"]], [10, 0])
        self.assertEqual((row["group_us"], row["throttles"], row["throttled_us"]), (40, 1, 5))

    def test_bad_evidence(self):
        for bad in (END[:-1], END[:-10], END.replace(b" 88 ", b" 89 "),
                    END.replace(b"11 9", b"10 9"), END.replace(b"21 9", b"20 9"),
                    END.replace(b"110", b"99"), END.replace(b"170", b"129"),
                    END.replace(b" 17 ", b" 0 "), END.replace(b" 17 ", b" NaN "),
                    END.replace(b"11 9", b"11 8"), END.replace(b"40 1", b"30 1")):
            with self.subTest(bad=bad), self.assertRaises(evidence.Invalid):
                scheduler.interval(START, bad, "worker")
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                check_stock.schedule([START, bad], "worker")
        with self.assertRaises(evidence.Invalid):
            scheduler.interval(START, END, "sync")

    def test_threshold_direction_and_unavailable_queue(self):
        def block(us, cpu, queue):
            return dict(us=us, scheduler=dict(backend=dict(cpu_ns=cpu, queue_ns=queue),
                        workers=[], throttles=0, throttled_us=0))
        pair = dict(noise=6, members=[block(106, 5000, 4000), block(100, 5500, 1000)])
        self.assertEqual(scheduler.contrast(pair)["cpu_ns"], -500)
        edge = dict(noise=5, members=[block(100, 1, 0), block(105, 4000, 0)])
        cells = [dict(stream=[pair]*3, cold=[edge]*3)]*4
        summary = scheduler.summarize(cells)
        self.assertEqual((summary["queue_half"], summary["cpu_half"]), (12, 0))
        raw = [dict(us=[m["us"] for m in p["members"]],
                    blocks=[m["scheduler"] for m in p["members"]]) for p in (edge, pair)]*12
        self.assertEqual(check_stock.scheduling_counts(raw), summary)
        for m in pair["members"]:
            m["scheduler"]["backend"]["queue_ns"] = 0
        self.assertIsNone(scheduler.summarize(cells)["queue_half"])

    def test_requires_width_and_host(self):
        with self.assertRaises(evidence.Invalid):
            exposure.study(None, None, "scheduler")
        with self.assertRaises(evidence.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True,
                            stock_only=True, exposure="scheduler")
        with patch.object(observer.isolated, "execute") as run:
            run.side_effect = RuntimeError("no container")
            with patch.object(Path, "mkdir"), self.assertRaises(RuntimeError):
                observer.launch(Path("."), "worker", 128, True, b"", binary=True,
                                stock_only=True, exposure="scheduler", nonce="a"*32)
        self.assertEqual(len(run.call_args.kwargs["admission"]), 36)
        self.assertIn("/schedstat", run.call_args.args[3])
