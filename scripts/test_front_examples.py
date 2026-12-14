"""Independent checks on all 11 volumes, including the failed candidates."""
from itertools import combinations
import unittest
import numpy as np

from scripts import front_recheck as recheck

ex = recheck.ex
read = ex.layout.read


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = read(ex.OUTPUT)
        cls.second = read(recheck.OUTPUT)
        cls.cells = ex.surviving()

    def test_archive(self):
        self.assertEqual(self.first['sources'],ex.sources())
        self.assertEqual(self.second['sources'],recheck.sources())
        self.assertEqual(self.first['upper'],ex.share.solve(*self.cells,-65,-140))
        self.assertEqual([len(v) for v in self.cells],[38136,6883])
        self.assertEqual(len(self.first['upper']['branches']),8)
        self.assertEqual(self.first['upper']['best'],925)
        self.assertEqual([v['motion']['overlap'] for v in self.first['cases']],[3,49,37,5])

    def test_selection(self):
        for old,repeated in ((self.first,ex.examples(*self.cells)),(self.second,recheck.choose(*self.cells))):
            self.assertEqual([v['items'] for v in old['cases']],[v['items'] for v in repeated])

    def test_fixed_rear_limit(self):
        candidates = self.second['cases']
        self.assertEqual([v['motion']['overlap'] for v in candidates],[0,1,0,1,7911])
        self.assertEqual([v['poses']['overlap'] for v in candidates],[0,0,0,0,17])
        bound = max(v['minDepthMm']*-1 for v in read(ex.BASE)['limits']
                    if v['kg']==60 and v['profile']=='short')
        for v in (candidates[0],candidates[2]):
            front = [b for b in v['items'] if b['index'] in (0,1,9,10)]
            for j,prop in enumerate(v['properties']):
                moment = sum(b['kg'][j]*b['centre'][2] for b in front)
                self.assertAlmostEqual(moment,906.2)
                best = prop['bestMm']+(self.first['upper']['best']-moment)/24
                self.assertLess(best,-bound-.93)

    def test_layout_and_depth(self):
        rear = read(ex.layout.OUTPUT)['sampled']['layouts']['rear']['items']
        for case in self.first['cases']+self.second['cases']:
            boxes = case['items']
            self.assertEqual(len(boxes),11)
            for base,box in zip(rear,boxes,strict=True):
                self.assertEqual(sorted(base['mm']),sorted(box['mm']))
                self.assertEqual(base['kg'],box['kg'])
                if base['index'] not in (0,1,9,10):
                    self.assertEqual(base,box)
            for a,b in combinations(boxes,2):
                gap = abs(np.subtract(a['centre'],b['centre']))-np.add(a['mm'],b['mm'])/2
                self.assertGreater(max(gap),0)
                if a['index'] in (0,1) and b['index'] in (9,10):
                    self.assertGreaterEqual(gap[0],case['gap'])
            self.assertEqual(case['poses']['drawings'],51)
            self.assertEqual(case['motion']['drawings'],23730)
            crossings = case['poses']['overlap']+case['motion']['overlap']
            self.assertLessEqual(max(case['perMesh']),crossings)
            self.assertGreaterEqual(sum(case['perMesh']),crossings)
            for j,numbers in enumerate(case['properties']):
                self.assertAlmostEqual(numbers['bestMm'],(sum(v['kg'][j]*v['centre'][2] for v in boxes)
                                                          +[.74,.54][j]*350)/24)
                self.assertEqual(numbers['excluded'],sum(row['minDepthMm']>numbers['bestMm']
                                                         for row in read(ex.BASE)['limits']))
