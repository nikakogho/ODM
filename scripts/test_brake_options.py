"""Confirm the shortlist retains past spending, gaps and conflicting evidence."""
import json
import unittest

from scripts import brake_options as options


class BrakeOptions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((options.ROOT / options.OUTPUT).read_bytes())

    def test_reproduce(self):
        self.assertEqual(self.data, options.report())
        self.assertEqual(self.data['reference'], 'BFK458-12N')
        for key in ('configuredPairUsd', 'installedKg', 'verifiedStop', 'customHarnessKg',
                    'customHarnessUsd', 'completeProjectUsd'):
            self.assertIsNone(self.data[key])

    def test_prices(self):
        basic, compact = self.data['examples']
        self.assertEqual((basic['pairUsd'], compact['pairUsd']), (528.06, 598.07))
        for ex in (basic, compact):
            self.assertEqual(ex['listedStock'], 0)
            self.assertAlmostEqual(ex['savingUsd'] + ex['pairUsd'], 872.77)
            for key, rope in [('regular', 274.95), ('sale', 219.96), ('twoShort', 419.90)]:
                row = ex['costs'][key]
                partial = 358.34 + 304.99 + 258 + rope + ex['pairUsd']
                self.assertAlmostEqual(row['newUsd'], partial)
                self.assertAlmostEqual(row['withPaidUsd'], partial + 416.29)
                self.assertAlmostEqual(row['preferredRoomUsd'], 2000 - partial - 416.29)
                self.assertLess(row['preferredRoomUsd'], 0)
                self.assertAlmostEqual(row['stretchRoomUsd'], 3000 - partial - 416.29)

    def test_mass_conflict(self):
        basic, compact = self.data['examples']
        for ex, kg in [(basic, 4.7), (compact, 5.7)]:
            self.assertEqual(ex['sellerUnitKg'], 1)
            self.assertEqual(set(ex['weights']), {'catalogue'})
            w = ex['weights']['catalogue']
            self.assertEqual(w['pairKg'], 2 * kg)
            self.assertAlmostEqual(ex['extraKg'], 2 * kg - 7)
            self.assertAlmostEqual(w['upperRoomKg'], 22.99 - 14.95934 - 2 * kg)
            self.assertLess(w['upperRoomKg'], 0)
            self.assertAlmostEqual(w['lowerRoomKg'], 2.11)
            self.assertAlmostEqual(w['partialKg'], 19.85934 + 2 * kg)
            self.assertAlmostEqual(w['roomKg'], 30 - w['partialKg'])
        self.assertGreater(basic['weights']['catalogue']['roomKg'], 0)
        self.assertLess(compact['weights']['catalogue']['roomKg'], 0)
