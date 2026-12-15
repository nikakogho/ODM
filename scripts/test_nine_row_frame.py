"""Independent moment and segment-distance checks for the revised row comparison."""
from math import cos, sin
from types import SimpleNamespace
import unittest

import numpy as np

from scripts import nine_row_frame as study


class RowFrame(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.base,cls.fixed,cls.R,cls.items = study.frame.frame()

    def test_pins_and_controls(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual((d['kg'],d['shape'],d['frameSegments'],d['boxes'],d['controls'],d['radiusMm']),
                         (60,'short',16,9,5,10))
        self.assertAlmostEqual(d['gearKg'],30+1.56+3.2*.45359237-2.5)
        old = study.read(study.frame.OUTPUT)
        self.assertEqual([(r['order'],r['stepMm'],r['planeMm']) for r in self.rows],
                         [(o,s,p) for o,s in [('LDB',0),('LBD',10),('LBD',20)]
                          for p in [140,145,150,155,160,165,175]])
        for row,original in zip(self.rows[:7],old['rows'],strict=True):
            for key in ('entry','start','full'):
                self.assertEqual(row[key],original[key])
        for key in ('transition','loadedMotion','physicalFit'):
            self.assertIsNone(d[key])

    def test_moments_and_entries(self):
        ref = self.rows[3]['upper']
        drive_power = 2.84+3.2*.45359237
        translated = drive_power+8.56
        total = translated+4.96+2
        self.assertEqual([(r['stepMm'],r['planeMm']) for r in self.rows if r['entry']!='flat'],
                         [(0,165),(0,175),(10,175)])
        for r in self.rows:
            self.assertIsNone(r['stop'])
            step = r['stepMm']
            vertical = (153*drive_power-155.4*8.56) if step else 0.
            rear = step*translated-(r['planeMm']-155)*total
            observed = (np.array(r['upper'])-ref)*self.data['upperKg']*1000
            np.testing.assert_allclose(observed,[vertical,rear],atol=1e-9,rtol=0)
            self.assertEqual(r['entry']=='flat',r['heelMm']>0)
            self.assertGreater(r['loadedHeelMm'],0)
            self.assertEqual(r['flatRad'],r['loadedRad'])
            self.assertAlmostEqual(r['fullShare'],min(r['fullRowsN'])/sum(r['fullRowsN']))
            self.assertLess(max(r[k] for k in ('linear','angular','endLinear','endAngular')),1e-6)

    def test_all_6048_segment_pairs(self):
        half = np.array([size for i,c,size in self.items])/2
        for r in self.rows:
            centres = np.array([c for i,c,size in self.items])
            centres[:,2] -= r['planeMm']-155
            if r['stepMm']:
                centres[4:,2] += r['stepMm']
                centres[4:7,1] += 153
                centres[7:,1] -= 155.4
            for key,angles in [('start','loadedRad'),('full','endRad')]:
                lower,upper = r[angles]
                c,s = cos(lower-upper),sin(lower-upper)
                spans = self.fixed @ self.R.T @ np.array([[1,0,0],[0,c,s],[0,-s,c]])
                origin = spans[:,0,None,:]-centres
                direction = (spans[:,1]-spans[:,0])[:,None,:]
                # The squared distance is convex on a segment. Bisect its
                # derivative, independently of the piecewise production code.
                lo,hi = np.zeros((16,9,1)),np.ones((16,9,1))
                for _ in range(55):
                    t = (lo+hi)/2
                    p = origin+t*direction
                    sign = ((p-np.clip(p,-half,half))*direction).sum(axis=2,keepdims=True)
                    lo,hi = np.where(sign<0,t,lo),np.where(sign<0,hi,t)
                distances = np.linalg.norm(p-np.clip(p,-half,half),axis=2)
                gap = r[key]
                self.assertAlmostEqual(distances.min(),gap['minBoxMm'],places=8)
                self.assertAlmostEqual(distances[gap['span'],gap['box']],gap['minBoxMm'],places=8)
                self.assertEqual(int((distances<=10).sum()),gap['withinRadius'])

    def test_missing_root_is_not_a_pass(self):
        def missing(*args):
            raise ValueError('f(a) and f(b) must have different signs')
        row = study.check(175,SimpleNamespace(upper=(0,0)),None,missing)
        self.assertEqual(row['stop'],'unbracketed')
        for k in ('entry','start','full'):
            self.assertIsNone(row[k])


if __name__ == '__main__':
    unittest.main()
