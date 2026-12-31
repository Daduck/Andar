import unittest

from . import frozen, publication


class PublicationTests(unittest.TestCase):
    def test_require_the_whole_history(self):
        files, manifest = {}, []
        for i, stage in enumerate(publication.STAGES):
            data = b"" if i == 4 else bytes([i])*8192
            files[stage+".bin"] = data
            path = [10, 10, 10, 11, 12, 12][i]
            answer = "0|0" if i == 4 else f"100|{35350+(i == 1)}"
            manifest.append(f"{stage}|base/5/{path}|{len(data)}|{answer}|{frozen.sha(data)}")
        raw = files["manifest"] = "\n".join(manifest).encode()
        self.assertEqual(len(publication.inspect(files)), 6)
        for bad in (raw.replace(b"35351", b"35350"), raw.replace(b"/11|", b"/10|"),
                    raw.replace(b"refill|base/5/12", b"refill|base/5/13"),
                    raw.replace(b"empty|", b"refill|"), raw.split(b"empty|")[0]):
            with self.assertRaises(ValueError):
                publication.inspect(dict(files, manifest=bad))
        files["restore.bin"] = files["initial.bin"]
        with self.assertRaises(ValueError):
            publication.inspect(files)
