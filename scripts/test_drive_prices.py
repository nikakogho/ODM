import json
import unittest

from scripts import drive_prices as prices


class TestDrivePrices(unittest.TestCase):
    def setUp(self):
        self.p = prices.report()

    def test_saved_report(self):
        self.assertEqual(self.p, json.loads((prices.ROOT / prices.OUTPUT).read_bytes()))
        for key in 'totalUsd', 'additionalUsd', 'equivalent':
            self.assertIsNone(self.p[key])

    def test_pair_conversion(self):
        self.assertEqual(self.p['gearPairUsd'], 479.98)
        self.assertEqual(self.p['brakePairUsd'], 727.10)
        self.assertEqual(self.p['threePairsUsd'], 1465.08)
        self.assertEqual(self.p['beforeHarnessUsd'], -91.32)
        self.assertEqual(prices.cents('10.005'), 1001)

    def test_comparable_stock(self):
        rows = self.p['stock']
        self.assertEqual([r['outside'] for r in rows], [1346, 403, 403, 1395, 403, 11])
        self.assertEqual(rows[0]['afterLimitersUsd'], 535.81)
        self.assertEqual(rows[3]['newListedUsd'], 1995.02)
        self.assertEqual(rows[3]['withPaidUsd'], 2411.31)
        self.assertEqual(rows[3]['afterGearsUsd'], 315.79)
        self.assertEqual(rows[4]['afterGearsUsd'], -4.20)
        for r in rows:
            self.assertLess(r['roomWithoutLimiterPricesUsd'], 0)
            self.assertAlmostEqual(r['withPaidUsd'] - r['newListedUsd'], 416.29)
            self.assertAlmostEqual(r['leftUsd'] + r['withPaidUsd'], 2000)
            self.assertAlmostEqual(r['leftUsd'] + 727.10, r['afterGearsUsd'])
            self.assertAlmostEqual(r['newListedUsd'] - r['harnessAndLineUsd'], 1465.08)

    def test_integrated_pair_only(self):
        regular, coupon = self.p['integrated']
        self.assertEqual(regular['pairUsd'], 2198)
        self.assertEqual(coupon['pairOverBenchmarkUsd'], 88.10)
        for row in regular, coupon:
            self.assertEqual(row['singleUsd'] * 2, row['pairUsd'])
