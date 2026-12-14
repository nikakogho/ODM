"""Regression tests for the two-channel, partial-scope comparison."""
import unittest
from unittest.mock import patch
from scripts import drive_comparison as study


class DriveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.report()

    def test_report(self):
        self.assertEqual(self.data, study.read(study.OUTPUT))

    def test_common_allowances(self):
        rows = self.data['custom'] + self.data['integrated']
        for r, pair, line in zip(rows, [23.26,23.46,16.2,27.4], [.6,.6,3.28,3.28], strict=True):
            self.assertAlmostEqual(r['poweredPairKg'], pair)
            self.assertAlmostEqual(r['noLineKg'], pair + 2)
            self.assertAlmostEqual(r['fullKg'], pair + 2 + line)
            for trial, gap in zip([20,30,40], r['remainingKg'], strict=True):
                self.assertAlmostEqual(gap + r['fullKg'], trial)
            for key in ('completeUsd','installedKg','equivalent'):
                self.assertIsNone(r[key])

    def test_custom_bounds(self):
        self.assertEqual(self.data['groupKg'], [15.96,16.16])
        self.assertEqual(self.data['groupSpaceKg'], [6.64066,16.64066,26.64066])
        for r, low, high, left in zip(self.data['custom'], [-5.26,-5.46], [.74,.54], [.68,.48], strict=True):
            self.assertEqual(r['upperGapKg'][1:], [low,high])
            self.assertEqual(round(30-r['withFrameRollersKg'], 2), left)
            self.assertGreater(r['requiredUpperPercent'][0],100)
            self.assertLess(r['requiredUpperPercent'][2],60)

    def test_redistribution(self):
        moves = self.data['moves']
        self.assertEqual((moves['tested'], len(moves['passing']), moves['intact']), (128,29,0))
        self.assertEqual(moves['mechanicalKg'], [18.76,18.96])
        self.assertEqual(moves['lowerRoomKg'],9.4)
        for r in moves['passing']:
            count = len(set(r['moved']) & {'gear','brake','limiter','motor'})
            self.assertIn(count, (1,2,3))
            for i,total in enumerate([23.26,23.46]):
                self.assertAlmostEqual(r['lowerBoxesKg'][i]+r['upperBoxesKg'][i], total)
                self.assertLessEqual(r['lowerBoxesKg'][i],9.4)
                self.assertLessEqual(r['upperBoxesKg'][i],18)

    def test_cash(self):
        rows = self.data['custom'] + self.data['integrated']
        self.assertEqual([r['listedPairUsd'] for r in rows], [258,258,16305.88,38924.68])
        for r in rows:
            self.assertAlmostEqual(r['paidPlusListedUsd'], 416.29 + r['listedPairUsd'])

    def test_wearer_is_separate(self):
        self.assertEqual([r['wearerKg'] for r in self.data['burden']],list(range(60,121,10)))
        for r in self.data['burden']:
            self.assertEqual(r['combinedKg'],[r['wearerKg']+t for t in [20,30,40]])
        self.assertEqual([self.data['burden'][i]['gearPercent'][1] for i in [0,-1]], [50,25])

    def test_inconsistent_length_rejected(self):
        original = study.read
        def altered(path):
            row = original(path)
            if path == study.INPUT:
                row['metresPerSide'] = 25
            return row
        with patch.object(study,'read',altered), self.assertRaises(ValueError):
            study.report()
