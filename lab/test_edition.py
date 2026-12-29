from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import edition as ed


class EditionTests(unittest.TestCase):
    def test_checkout_line_endings(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ed.d, "WEB", Path(folder)):
            for newline in (b"\n", b"\r\n"):
                (Path(folder)/"page").write_bytes(b"test"+newline)
                self.assertEqual(ed.asset("page"), b"test\n")

    def test_strict_input(self):
        for raw in (b'{"v":1,"v":2}', b'{"cpu":NaN}'):
            with self.assertRaises(ValueError):
                ed.strict(raw)
        for text in ("https://example.org", "/private", "owner@example.org", "10.0.0.1"):
            with self.assertRaises(ValueError):
                ed.fields({"nested": [text]})
        expected = ed.fields({"nested": [{"value": 2}]})
        self.assertNotEqual(expected, ed.fields({"nested": [{"value": 2, "token": 4}]}))

    def test_exact_pin_and_structure(self):
        data = {"cells": [{"number": 2}], "version": 1}
        raw = ed.encode(data)
        with patch.dict(ed.d.STUDIES, {"7a": "cells"}, clear=True), \
                patch.object(ed.d, "read_studies", return_value={"/7a/progress.json": raw}):
            pins = {"7a": ed.digest(raw)}
            shapes = {"7a": ed.fields(data)}
            self.assertEqual(ed.review(None, pins, shapes), {"7a": data})
            for bad in ((pins, {"7a": "bad"}), ({"7a": "bad"}, shapes)):
                with self.assertRaises(ValueError):
                    ed.review(None, *bad)

    def test_immutable_install(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            old = {"index.html": b"first"}
            first = ed.install(old, out)
            self.assertEqual(first, ed.install(old, out))
            second = ed.install({"index.html": b"second"}, out)
            self.assertNotEqual(first, second)
            self.assertEqual((first/"index.html").read_bytes(), b"first")
            (first/"extra").touch()
            with self.assertRaises(ValueError):
                ed.install(old, out)
