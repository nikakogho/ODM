"""Check independent arithmetic and the boundary between priced and unknown items."""
import json
import unittest

from scripts import system_screen as screen


class TestScreen(unittest.TestCase):
    def setUp(self):
        self.data = screen.report()
        self.custom, self.small, self.icx, self.acx = self.data['cases']

    def test_rebuild(self):
        self.assertEqual(self.data, json.loads((screen.ROOT / screen.OUTPUT).read_bytes()))
        for case in self.data['cases']:
            for key in ['totalUsd', 'installedKg', 'compatible']:
                self.assertIsNone(case[key])

    def test_cost(self):
        self.assertEqual(self.data['commonUsd'], 789.90)
        self.assertEqual(self.custom['listedNewUsd'], 1047.90)
        self.assertEqual(self.custom['leftUsd'], 535.81)
        self.assertEqual(self.small['paidPlusListedUsd'], 6206.19)
        for case in self.data['cases']:
            self.assertAlmostEqual(case['listedNewUsd'] + 416.29 + case['leftUsd'], 2000)

    def test_shared_drive(self):
        self.assertEqual(self.data['sample'], 5428)
        self.assertEqual([(r['heightsOutside'], r['leftUsd']) for r in self.data['stock']],
                         [(1346, 535.81), (403, -44.14), (403, -624.09)])

    def test_scope(self):
        self.assertEqual(len(self.custom['grid']), 6)
        for case, pairs in zip(self.data['cases'], [{23.26, 23.46}, {8.91}, {16.2}, {27.4}], strict=True):
            self.assertEqual({x['poweredPairKg'] for x in case['grid']}, pairs)
            for x in case['grid']:
                body = [1.935, 1.975, 2.075][x['size']]
                self.assertAlmostEqual(x['withHarnessKg'], body + x['poweredPairKg'])
                self.assertAlmostEqual(x['withLineKg'], x['withHarnessKg'] + 40 * .082)
                self.assertAlmostEqual(x['stressFullKg'], x['withLineKg'] + 3.45934)
                self.assertAlmostEqual(x['stressRoomKg'], 30 - x['stressFullKg'])
        for x in self.custom['grid']:
            self.assertLess(x['stressDryKg'], 30)
            self.assertLess(x['stressRoomKg'], 0)
        self.assertAlmostEqual(self.small['grid'][0]['withLineKg'], 14.125)
        self.assertAlmostEqual(self.small['grid'][-1]['withLineKg'], 14.265)
