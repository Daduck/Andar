from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import evidence as e, history, public


def sample(db, cfg, counts=(80, 110)):
    # Synthetic publication test only. Never mix with research journals.
    identity = {"build": {"os": "linux"}, "host": "/private/test/path"}
    with patch.object(e, "identity", return_value=identity), patch.object(e, "input_hash", return_value="x"):
        history.create(db, cfg)
    name = cfg["campaign"]
    for i, count in enumerate(counts):
        with history.transaction(db):
            h = history.History(db, name)
            req = h.request(i)
            history.append(db, name, "running", i, 1, request=req)
            scores = [dict(candidate=p, workload=c, metric="source_bytes",
                           reference=100*8192, value=count*8192)
                      for c in e.CASES for p in e.CANDIDATES]
            history.finish(db, req, "accepted", 1, 2, scores=scores)


class Publication(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = history.connect(self.root)
        self.addCleanup(self.db.close)
        cfg = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        sample(self.db, cfg)

    def test_projection_is_repeatable(self):
        raw = public.publish(self.root)
        self.assertNotIn(b"/private", raw)
        self.assertNotIn(b"sha256", raw)
        self.assertEqual(raw, public.publish(self.root))
        attempts = json.loads(raw)["campaigns"][0]["attempts"]
        self.assertEqual([a["scores"][0]["delta"] for a in attempts], [20, -10])
        with self.assertRaises(e.Invalid):
            public.snapshot([self.root, self.root])

    def test_idle_publication_and_repair(self):
        raw = public.publish(self.root)
        with patch("os.replace", side_effect=AssertionError("identical rewrite")):
            self.assertEqual(public.publish(self.root), raw)
        path = self.root / "progress.json"
        path.write_bytes(b"!" * len(raw))
        self.assertEqual(public.publish(self.root), raw)
        self.assertEqual(path.read_bytes(), raw)

    def test_reject_unknown_fields(self):
        h = history.History(self.db, "first")
        for extra in (dict(path="/secret"), dict(metric="other"), dict(value=float("nan"))):
            changed = deepcopy(h)
            changed.events[-1]["payload"]["scores"][0].update(extra)
            with self.assertRaises(e.Invalid):
                public.project(changed, "test")

    def test_independent_confirmation(self):
        cfg = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        for name, seeds, counts in [("primary", [42, 2], (80, 81)),
                                     ("repeat", [13, 14], (82, 83)),
                                     ("negative", [41, 12], (120, 110))]:
            sample(self.db, cfg | dict(campaign=name, seeds=seeds), counts)
            history.append(self.db, name, "finished")
        with self.assertRaises(e.Invalid):
            public.confirm(self.db, "primary", "primary")
        public.confirm(self.db, "primary", "repeat")
        public.confirm(self.db, "negative", "repeat")
        views = public.snapshot([self.root])["campaigns"]
        self.assertTrue(views[1]["attempts"][-1]["scores"][0]["confirmed"])
        self.assertNotIn("confirmed", views[3]["attempts"][-1]["scores"][0])
        self.assertEqual(views[1]["state"], "finished")

    def test_publication_is_atomic(self):
        original = public.publish(self.root)
        history.append(self.db, "first", "pause")
        with patch("os.replace", side_effect=OSError("test")):
            with self.assertRaises(OSError):
                public.publish(self.root)
        self.assertEqual((self.root / "progress.json").read_bytes(), original)
        self.assertNotEqual(public.publish(self.root), original)
