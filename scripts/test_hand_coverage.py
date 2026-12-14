import importlib.util
import json
import unittest

import numpy as np

from scripts import hand_coverage as study


class HandCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.saved = json.loads((study.ROOT / 'project/hand-coverage.json').read_bytes())

    def test_denominators_and_flags(self):
        totals = self.saved['totals']
        for key, total, flags in [('complete', 7910, 116), ('scheduled', 662, 10),
                                  ('leftBent', 66, 0)]:
            self.assertEqual(totals[key], dict(n=total, bothUsable=total, flaggedEither=flags,
                                                usableUnflagged=total-flags))
        for c in self.saved['clips'].values():
            self.assertEqual(c['clock']['kept'], c['scheduled']['n'])
            for k in study.HANDS:
                self.assertEqual(c['markers'][k]['finite'], c['total'])
                self.assertEqual(c['markers'][k]['negativeResiduals'], 0)
            self.assertEqual(set(c['ignoredSuffixes'].values()), {'Unknown'})
        second = self.saved['clips']['01_04']
        self.assertEqual(second['leftBent']['n'], 66)
        self.assertEqual(second['scheduledLeftBent'], 6)
        self.assertEqual(second['leftBent']['L']['consecutivePairs'], 65)

    def test_no_bridge_across_gaps_or_degenerate_triangles(self):
        raw = {'LWRA': np.tile([5., 0, 0], (6, 1)), 'LWRB': np.tile([-5., 0, 0], (6, 1)),
               'LFIN': np.tile([0., 1, 0], (6, 1)), 'LELB': np.tile([5., -1, 0], (6, 1))}
        raw['LFIN'][1] = np.nan
        raw['LFIN'][3] = [1, 0, 0]
        raw['LWRB'][4, 0] = -7
        raw['LWRB'][5, 0] = -8
        mask = np.ones(6, dtype=bool)
        usable, flagged, describe = study.side_data(raw, 'L', mask)
        self.assertEqual(usable.tolist(), [True, False, True, False, True, True])
        self.assertEqual(flagged.tolist(), [False, False, False, False, False, True])
        row = describe(mask)
        self.assertEqual((row['finite'], row['degenerate'], row['consecutivePairs']), (5, 1, 1))
        self.assertIsNone(row['unflaggedTurnDegrees'])
        self.assertEqual(row['forearmDegrees']['min'], 0)

    @unittest.skipUnless(importlib.util.find_spec('ezc3d') and
                         all((study.ROOT / 'tmp/pose-study' / (name + '.c3d')).exists()
                             for name in study.rig.source.PLAN['files']), 'Requires local C3D clips and ezc3d')
    def test_local_reproduction(self):
        self.assertEqual(study.report(), self.saved)


if __name__ == '__main__':
    unittest.main()
