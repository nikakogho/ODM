"""Check pinned comparison scopes and retained unknowns."""
import unittest
from scripts import nine_low_speed as study


class LowSpeed(unittest.TestCase):
    def test_overlap(self):
        data = study.report()
        self.assertEqual([round(v,2) for v in data['sweepRpm']],[.76,3.82,9.55])
        self.assertCountEqual([(r['kg'],r['dt']) for r in data['rows']],
                              [(k,t) for k in (60,120) for t in (.00025,.0005)])
        for r in data['rows']:
            self.assertAlmostEqual(r['bandPeakNm'],12.302 if r['kg']==60 else 21.247,delta=.001)
            self.assertTrue(r['bandPeakNm']<=r['peakNm']<21.31)
            for key in ('forwardBandS','reverseBandS'):
                self.assertTrue(1.625<=r[key]<=1.62525)

    def test_unknowns(self):
        source = study.read(study.INPUT)
        self.assertEqual(source['olderOverload']['minimumTimedLoadNm'],50)
        self.assertIsNone(source['independentSweep']['externallyMeasuredLoadNm'])
        self.assertEqual(source['independentSweep']['correctedBreakawayNm'],.902)
        result = study.report()
        for key in ('pricedLowSpeedLossW','pricedReverseEfficiency','compatible'):
            self.assertIsNone(result[key])


if __name__=='__main__':
    unittest.main()
