import io
from pathlib import Path
import tarfile
import tempfile
import unittest

from . import evidence, frozen


class FrozenTests(unittest.TestCase):
    def test_promotion_and_eviction(self):
        self.assertEqual(frozen.lru([1, 2, 1, 3, 2, 1], 2), "MMHMMM")
        self.assertEqual(frozen.lru([1, 2, 1, 3, 2, 1], 3), "MMHMHH")

    def test_bad_tar_member_or_duplicate(self):
        for names in (["../outside"], ["file", "file"], ["/path"]):
            with tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp)/"data"
                with tarfile.open(path, "w") as archive:
                    for name in names:
                        archive.addfile(tarfile.TarInfo(name), io.BytesIO())
                with self.assertRaises(evidence.Invalid):
                    frozen.unpack(path)

    def test_wrong_relation_checksum_or_partial_page(self):
        files = {"cluster": b"42", "method": b"sync",
                 "map": b"fixture|base/1/2|8192\nfixture_pkey|base/1/3|8192",
                 "fixture.bin": bytes(8192), "fixture_pkey.bin": bytes(8192), "checks": b""}
        with self.assertRaisesRegex(evidence.Invalid, "fork manifest"):
            frozen.inspect(files, "sync")
        files["fixture_fsm.bin"] = b"short"
        with self.assertRaisesRegex(evidence.Invalid, "partial page"):
            frozen.inspect(files, "sync")
        with self.assertRaisesRegex(evidence.Invalid, "identity"):
            frozen.inspect(files, "worker")
