"""Offline checks of paired-link angle comparisons and the lower drawing clock."""
import unittest

from scripts import nine_leg_coverage as study


class LegCoverage(unittest.TestCase):
    def test_common_pose_required(self):
        import numpy as np
        x,y = [1.,0.,0.],[0.,1.,0.]
        # Neither stored pair can exactly match both thighs at once.
        axes = np.asarray([[x,x,y,x],[y,x,x,x],[x,x,x,x]])
        d = study.nearest(axes,[0,1],[('test',7)],[0,2])
        self.assertEqual(d['maxDeg'],90)
        self.assertEqual(d['frame'],7)
        self.assertEqual(study.nearest(axes,[0,1,2],[('test',7)],[0,2])['maxDeg'],0)

    def test_selection_and_limits(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['completeFrames'],7910)
        self.assertEqual(d['extra'],[['01_02',788],['01_02',790],['01_02',795],['01_04',810]])
        self.assertEqual([r['poses'] for r in d['rows']],[51,122,730,734])
        self.assertEqual({r['shape'] for r in d['models']},{'short','middle','tall'})
        for m in d['models']:
            self.assertEqual((m['hipPairs'],m['footFrames']),(1,1))
        for r in d['rows']:
            self.assertEqual(r['poses'],r['recorded']+2)
            self.assertEqual(r['poses'],r['distinctThighPairs'])
            for k in ('maxDeg','p95Deg'):
                self.assertLessEqual(r['thigh'][k],r['leg'][k])
        for k in ('thigh','leg'):
            for metric in ('maxDeg','p95Deg'):
                scores = [r[k][metric] for r in d['rows']]
                self.assertEqual(scores,sorted(scores,reverse=True))
                self.assertEqual(scores[-2],scores[-1])
        peak = d['rows'][-1]['thigh']
        self.assertEqual((peak['clip'],peak['frame']),('01_04',3666))
        self.assertAlmostEqual(peak['maxDeg'],17.53,2)
        self.assertAlmostEqual(peak['p95Deg'],3.50,2)
        low,center,high = d['backWaistMarkers']['adjacentAndPeakMm']
        self.assertGreater(center,max(low,high))
        self.assertIsNone(d['synchronizedMotion'])
        self.assertIsNone(d['physicalFit'])
