"""Protocol failures must stop the offline comparison."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest

from . import evidence as e, frozen, shadow, shadow_faults


class ShadowTests(unittest.TestCase):
    def test_unchanged_response_identity_and_size(self):
        frame = shadow.FRAME.pack(b"ADR1", 1, 21, 0, 1, 0)
        data = bytes(frozen.PAGE)
        self.assertEqual(shadow.exchange(BytesIO(), BytesIO(frame+data), 1, 21, 0, 1, 0), data)
        for response in (b"", frame[:-1], frame+data[:-1], frame[:28]+b"\x03\0\0\0",
                         shadow.FRAME.pack(b"ADR1", 2, 21, 0, 1, 0)+data):
            with self.assertRaises(e.Invalid):
                shadow.exchange(BytesIO(), BytesIO(response), 1, 21, 0, 1, 0)

    def test_recheck_publication_after_consuming_reply(self):
        frame = shadow.FRAME.pack(b"ADR1", 1, 21, 0, 1, 0)
        data = bytes(frozen.PAGE)
        reader = BytesIO(frame+data)

        def current():
            self.assertEqual(reader.tell(), len(frame+data))
            return (21, 2)

        self.assertEqual(shadow_faults.compare(reader, frame, (21, 0), current, data), "changed")
        self.assertEqual(shadow_faults.compare(BytesIO(frame+data), frame, (42, 0),
                                               lambda: (42, 0), data), "stale")
        with self.assertRaises(e.Invalid):
            shadow.receive(BytesIO(frame[:28]+bytes([4, 0, 0, 0])), frame)

    @unittest.skipUnless(frozen.BINARY.exists() and shadow.BINARY.exists(), "build both release examples")
    def test_offline_fault_matrix(self):
        self.assertEqual(shadow_faults.study(), dict(
            matched=2, changed=4, stale=2, ineligible=2, failed=2,
            unmatched=2, truncated=2, mismatch=2, recovered=18))

    def test_rejects_changed_bytes(self):
        raw = bytes(frozen.PAGE)+b"X"*frozen.PAGE
        shadow.check_bytes(raw, frozen.PAGE, b"X"*frozen.PAGE)
        with self.assertRaises(e.Invalid):
            shadow.check_bytes(raw, frozen.PAGE, b"X"*(frozen.PAGE-1)+b"Y")

    @unittest.skipUnless(frozen.BINARY.exists() and shadow.BINARY.exists(), "build both release examples")
    def test_real_transport_rejects_stale_and_padding_then_serves_valid_pages(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            data = b"".join(bytes([n])*frozen.PAGE for n in range(3))
            (p/"pages.bin").write_bytes(data)
            (p/"observed.txt").write_text("1\n")
            frozen.oracle(p, dict(generation=72, pages=3, observations=1), "pack")
            with shadow.responder(p, 72, 3) as (writer, reader):
                for i, args in enumerate([(71, 0, 1, 1), (72, 2, 2, 2), (72, 1, 2, 0)], 1):
                    result = shadow.exchange(writer, reader, i, *args)
                    self.assertEqual(result, b"" if i < 3 else data[frozen.PAGE:])
