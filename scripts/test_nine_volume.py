"""Check volumes in independent units against the public controls."""
from math import pi
import unittest

from scripts import nine_volume as study


class Volume(unittest.TestCase):
    def test_one_litre_and_rejections(self):
        self.assertAlmostEqual(study.cylinder(20,10/pi),1)
        self.assertEqual(study.cylinder(11,0),0)
        for d,m in [(0,1),(11,-1),(11,float('nan'))]:
            with self.assertRaises(ValueError):
                study.cylinder(d,m)
        with self.assertRaises(ValueError):
            study.reserve(11,4,dict(minPaidM=1,maxPaidM=2.1))

    def test_sources_and_scope(self):
        d = study.read(study.OUTPUT)
        self.assertEqual(d,study.report())
        self.assertEqual((d['diameterMm'],d['boxCount'],d['oldDrumPairL']),(11,9,18.27))
        self.assertAlmostEqual(d['boxesL'],8.0452080256)
        for key in ('installedL','storageL','availableSpaceL','physicalFit','requiredM'):
            self.assertIsNone(d[key])

    def test_purchased_excess_and_remainder(self):
        duty = study.read('project/nine-line-cost.json')
        d = study.read(study.OUTPUT)
        self.assertEqual([(r['carriedM'],r['purchasedM']) for r in d['rows']],
                         [(50,60.96),(45.72,45.72),(40,45.72)])
        litres_per_m = pi*.0055**2*1000
        for row in d['rows']:
            full = row['carriedM']*litres_per_m
            self.assertAlmostEqual(full,row['fullL'])
            self.assertAlmostEqual(full+d['boxesL'],row['perfectSumL'])
            self.assertAlmostEqual(row['pctOfBoxes'],100*full/d['boxesL'])
            for rec,run in zip(row['samples'],duty['rows'],strict=True):
                for v,k in [('minL','maxPaidM'),('maxL','minPaidM')]:
                    self.assertAlmostEqual(rec[v]+2*litres_per_m*run[k],full)
                self.assertTrue(0<row['minReserveL']<=rec['minL']<=rec['maxL']<=row['maxReserveL']<full)
            self.assertAlmostEqual(row['maxReserveL'],full-2*litres_per_m*
                                   min(r['minPaidM'] for r in duty['rows']))


if __name__=='__main__':
    unittest.main()
