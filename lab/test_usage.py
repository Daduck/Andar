import unittest

from . import cloud_budget, relay, usage


class ForecastTests(unittest.TestCase):
    def setUp(self):
        self.buckets = {relay.BUCKET}
        self.row = dict(recent=[dict(sum=dict(requests=500))],
                        month=[dict(sum=dict(requests=25000))],
                        sizes=[dict(dimensions=dict(bucketName=relay.BUCKET),
                                    max=dict(payloadSize=4096, metadataSize=200))])

    def check(self):
        return usage.forecast(self.row, self.buckets, 100, 4)

    def test_expiry_and_conservative_projection(self):
        self.row["recent"][0]["sum"]["requests"] = 2000
        record = self.check()
        self.assertEqual(record["other"]["writes"], 124000)
        self.assertEqual(cloud_budget.check(record, 101), cloud_budget.estimate(3, 4))
        with self.assertRaises(ValueError):
            cloud_budget.check(record, 86500)

    def test_missing_and_partial_usage(self):
        for field in ("sizes", "month", "recent"):
            with self.subTest(field=field), self.assertRaises(ValueError):
                usage.forecast(dict(self.row, **{field:[]}), self.buckets, 100, 4)
        self.buckets.add("unreported")
        with self.assertRaises(ValueError):
            self.check()

    def test_surge_and_invalid_values(self):
        for field in ("recent", "month"):
            for count in (False, None, -1, 400000):
                with self.subTest(field=field, count=count), self.assertRaises(ValueError):
                    row = dict(self.row, **{field:[dict(sum=dict(requests=count))]})
                    usage.forecast(row, self.buckets, 100, 4)
        self.row["sizes"][0]["max"]["metadataSize"] = 4_000_000_000
        with self.assertRaises(ValueError):
            self.check()
