import json
import unittest
from unittest.mock import patch

from bench.observer import check_memory
from . import evidence, memory_probe, memory_trials as trials, scan_groups


class MemoryTrials(unittest.TestCase):
    def test_capture_cli_takes_slot_before_launch(self):
        for kind in trials.AXIS:
            with patch("sys.argv", ["memory_trials", kind, "study", "--run", "packet"]), \
                    patch("lab.slot.exclusive") as lock, patch.object(trials, "run") as run, \
                    patch("lab.pressure.save") as save:
                trials.main()
                lock.return_value.__enter__.assert_called_once()
                self.assertEqual(run.call_args.args[1], kind)
                save.assert_called_once()

    def test_schedule_and_receipts(self):
        for kind in ("cpu", "sql"):
            schedule = list(trials.schedule(kind))
            self.assertEqual(len(schedule), 24)
            names = [f"{i:032x}" for i in range(1, 25)]
            commands, tickets = trials.commands(kind, names)
            self.assertEqual((len(commands), len(set(tickets))), (48, 144))
            with self.assertRaises(evidence.Invalid):
                trials.commands(kind, [names[0]]*24)
            self.assertEqual([x[0] for x in schedule], [16, 128]*12)
            if kind == "sql":
                self.assertTrue(all(x[3][0] == x[3][1] for x in schedule[:12]))
            for a, b in zip(schedule[12:14], schedule[14:16]):
                self.assertEqual(a[3], b[3][::-1])

    def test_binding_follows_each_worker(self):
        shot = b"verify backend 21 1 11 2\nverify worker 34 1 41 3\n"
        clean = b"verify backend 21 1 11\nverify worker 34 1 41\n"
        for reader in (scan_groups.verify_masks, check_memory.masks):
            self.assertEqual(reader(shot, "split"), clean)
            for bad in (shot.replace(b"41 3", b"41 2"), clean, shot.replace(b"11 2", b"11 0-3")):
                with self.assertRaises((evidence.Invalid, ValueError)):
                    reader(bad, "split")

    def test_placement_balance_and_concordance(self):
        commands, tickets = trials.commands("placement", [f"{i:032x}" for i in range(1, 25)])
        self.assertEqual(len(tickets), 144)
        self.assertEqual([cmd.split()[-1] for cmd in commands[::2]],
                         (["free"]*2+["split"]*4+["free"]*2)*3)
        pairs = []
        for width, step, ordinal, _ in trials.schedule("placement"):
            members = []
            for v in (10, 11):
                g = dict(us=8*v, backend=dict(voluntary=20-v, involuntary=1))
                members.append(dict(us=[v]*32, groups=[g]*4))
            pairs.append(dict(width=width, step=step, ordinal=ordinal, members=members))
        s = trials.placement_summary(pairs)
        self.assertEqual(s, check_memory.compare_placement(pairs))
        self.assertEqual(len(s), 12)
        for group in s.values():
            self.assertEqual(group, dict(drift=[10]*6, median_abs=10,
                                         voluntary=[-1]*6, involuntary=[0]*6))

    def test_large_sql_budgets_and_profiles(self):
        cmds, keys = trials.commands("large", [f"{i:032x}" for i in range(1, 25)])
        self.assertEqual(len(keys), 144)
        self.assertEqual([cmd.split()[-2:] for cmd in cmds[::2]],
                         [["split", "cold"], ["split", "stream"]]*12)
        self.assertEqual([int(cmd.split()[3]) for cmd in cmds[24:32]], [128, 512]*2+[512, 128]*2)
        pairs = []
        for profile, step, ordinal, sides in trials.schedule("large"):
            members = [dict(mb=mb, width=128, us=[100 if mb == 128 or profile == "cold" else 60]*32)
                       for mb, _ in sides]
            pairs.append(dict(profile=profile, step=step, ordinal=ordinal, members=members))
        stats = trials.sql_summary(pairs, "large")
        self.assertEqual(stats, check_memory.compare_sql(pairs, large=True))
        self.assertFalse(stats["cold"]["qualified_gain"])
        self.assertTrue(stats["stream"]["qualified_gain"])

    def test_retained_schedule_and_noise_gate(self):
        names = [f"{i:032x}" for i in range(1, 25)]
        commands, tickets = trials.commands("retained", names)
        self.assertEqual(len(tickets), 144)
        self.assertTrue(all("-stream-" in ticket for ticket in tickets))
        self.assertEqual(commands[0].split()[3:5], ["16", "24"])
        pairs = []
        for width, step, ordinal, sides in trials.schedule("retained"):
            members = [dict(mb=mb, width=width, us=[100 if mb == 16 else 90]*32) for mb, _ in sides]
            pairs.append(dict(width=width, step=step, ordinal=ordinal, members=members))
        stats = trials.sql_summary(pairs, "retained")
        self.assertEqual(stats, check_memory.compare_sql(pairs, True))
        self.assertEqual(stats["24"]["improvement"], [10]*6)
        self.assertTrue(stats["128"]["qualified_gain"])

    def test_fixed_read_limit_and_crossed_memory_orders(self):
        cmds, keys = trials.commands("fixed", [f"{i:032x}" for i in range(1, 25)])
        self.assertTrue(all("worker-128-cold" in k for k in keys))
        self.assertEqual([int(cmd.split()[3]) for cmd in cmds[24:32]], [16, 128, 32, 64, 128, 16, 64, 32])
        pairs = []
        for name, step, ordinal, sides in trials.schedule("fixed"):
            members = [dict(mb=mb, width=128, us=[100 if mb <= 32 else 80]*32) for mb, _ in sides]
            pairs.append(dict(contrast=name, step=step, ordinal=ordinal, members=members))
        stats = trials.sql_summary(pairs, "fixed")
        self.assertEqual(stats, check_memory.compare_sql(pairs, fixed_limit=True))
        self.assertEqual(stats["32-64"]["improvement"], [20]*6)
        self.assertTrue(stats["16-128"]["qualified_gain"])

    def test_retained_mixed_coverage(self):
        from .retention import profile
        samples = [[5000, 100]]
        for i in range(32):
            a, b = samples[-1]
            samples.extend([trials.ANSWER, [a+i, b+4425-i]])
        self.assertEqual(profile(samples), list(range(32)))
        samples[2][1] += 1
        with self.assertRaises(evidence.Invalid):
            profile(samples)

    def test_query_counters_and_units(self):
        data = ["[]", "[]", "[5000,9]"]
        for i in range(32):
            data += [str(trials.ANSWER), "Time: 53.026 ms", json.dumps([5000+(i+1)*4425, 9])]
        raw = ("\n".join(data+[str(trials.ANSWER)])+"\n").encode()
        self.assertEqual(trials.timings(raw)[1], [53026]*32)
        for old, new in ((b"9425", b"9424"), (b"[5000,9]", b"[5000,8]"),
                         (b"3500003500000", b"1"), (b"53.026", b"0.000")):
            with self.assertRaises(evidence.Invalid):
                trials.timings(raw.replace(old, new, 1))

    def test_noise_rejects_a_gain_without_dropping_it(self):
        pairs = []
        for mb, step, ordinal, sides in trials.schedule("sql"):
            members = [dict(width=w, us=[10000 if w == 24 else 8000]*32) for w, _ in sides]
            pairs.append(dict(mb=mb, step=step, ordinal=ordinal, members=members))
        for us, expected in ((10500, True), (10501, False)):
            pairs[0]["members"][1]["us"] = [us]*32
            s = trials.sql_summary(pairs)
            self.assertEqual(s, check_memory.compare_sql(pairs))
            self.assertEqual(s["16"]["qualified_gain"], expected)
            self.assertTrue(s["128"]["qualified_gain"])
            self.assertEqual(s["16"]["improvement"], [20]*6)

    def test_cpu_criterion_has_a_specificity_control(self):
        pairs = []
        for mb, step, ordinal, sides in trials.schedule("cpu"):
            members = []
            for width, mode in sides:
                treated = mode == "h" and (mb, width) != (16, 128)
                members.append(dict(mode=mode, io=[dict(count=1, ahead=int(not treated),
                                                        flags=[61 if treated else 0],
                                                        waits=int(treated), distance=1)]*32,
                                    groups=[dict(births=[], workers=[], throttles=0,
                                                 backend=dict(cpu_ns=105 if treated else 100,
                                                              user_ticks=0, kernel_ticks=0, calls=0,
                                                              returned=0, voluntary=1, involuntary=0))]*4))
            pairs.append(dict(mb=mb, step=step, ordinal=ordinal, members=members))
        self.assertTrue(all(trials.cpu_summary(pairs)["passed"].values()))
        for i in (0, 2):
            for m in pairs[i]["members"]:
                for g in m["groups"]:
                    g["backend"]["cpu_ns"] = 100
        self.assertFalse(trials.cpu_summary(pairs)["passed"]["16-24"])

    def test_resident_must_have_zero_reads(self):
        node = {"Node Type": "Seq Scan", "Relation Name": "fixture", "Actual Rows": 1000000,
                "Actual Loops": 1, "Shared Read Blocks": 0, "Shared Hit Blocks": 4425}
        doc = [{"Plan": {"Node Type": "Aggregate", "Actual Rows": 1, "Plans": [node]}}]
        memory_probe.resident(doc)
        node["Shared Read Blocks"] = 1
        with self.assertRaises(evidence.Invalid):
            memory_probe.resident(doc)
