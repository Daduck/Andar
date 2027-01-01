import unittest

from . import shadow_segments as s


class ReplyTests(unittest.TestCase):
    def test_require_the_whole_valid_range_and_no_data_on_rejection(self):
        page = bytes(8192)
        expected = [(1, b""), (0, page*2)]
        publication = 123, 42, 3
        first = s.REPLY.pack(1, *publication, 1, 0)
        second = s.REPLY.pack(2, *publication, 0, len(page)*2)+page*2
        data = first+second
        s.compare(data, expected, publication)
        for bad in [data[:-1], second+first, data+b"x", first+first+second, data[:-1]+b"x",
                    first, s.REPLY.pack(1, *publication, 1, len(page))+page+second]:
            with self.assertRaises(ValueError):
                s.compare(bad, expected, publication)
        for old in [(123, 42, 1), (123, 44, 3), (122, 42, 3)]:
            with self.assertRaises(ValueError):
                s.compare(data, expected, old)
