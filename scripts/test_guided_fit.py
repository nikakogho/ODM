"""Offline frame, contact and alignment checks."""
from itertools import product
import unittest

import numpy as np

from scripts import guided_fit as g


class Guided(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = g.READ(g.OUTPUT)

    def test_grid(self):
        self.assertEqual(self.d['sources'],g.sources())
        grid = {(v['kg'],v['sign'],v['dt']):v for v in self.d['runs']}
        self.assertEqual(set(grid),set(product((60,120),(-1,0,1),(.00025,.0005))))
        self.assertEqual(len(self.d['runs']),12)
        self.assertEqual(sum(r['observations'] for r in grid.values()),6676)
        for row in g.READ(g.a.OUTPUT)['rows']:
            r = grid[row['kg'],row['sign'],row['dt']]
            self.assertAlmostEqual(r['lastS'],row['endS'])
            self.assertEqual(r['observations'],1+int(np.ceil(50*r['lastS']-1e-8)))
            self.assertEqual(r['duplicates'],0)
            self.assertLess(r['maxJointMm'],1e-6)
            self.assertAlmostEqual(r['offset'][1],105.76033,places=4)

    def test_view(self):
        for kg,c in self.d['preview'].items():
            self.assertEqual(c['t'],2.2)
            self.assertEqual(c['bend'],[155,450,-500])
            np.testing.assert_allclose(np.array(c['upper'])@np.transpose(c['upper']),np.eye(3),atol=1e-9)
            self.assertAlmostEqual(np.linalg.det(c['upper']),1)
            normal = np.array(c['normal'])
            self.assertAlmostEqual(normal@c['up'],0)
            np.testing.assert_allclose(c['contacts']@normal,c['wall'],atol=1e-8)
            layout = g.READ(g.fit.OUTPUT)['layouts'][kg]
            depth = layout['tips']@normal-c['wall']
            self.assertGreater(min(depth),0)
            self.assertLess(max(depth),layout['maxDepth']+1e-8)
            self.assertEqual(c['high'],layout['high'])

    def test_alignment(self):
        for n in ['32','64']:
            joint = self.d['results'][n]['joint']
            waist = self.d['results'][n]['waist']
            for kg,poses in joint.items():
                self.assertEqual(len(poses),4)
                for key,row in poses.items():
                    self.assertEqual(len(row['flags']),13)
                    self.assertEqual(row['direct'],dict(profiles=0,cases=0))
                    self.assertEqual(row['each'][5]['cases'],78 if key=='arms-low' else 0)
                    self.assertGreater(row['floor']['mm'],78)
                    self.assertGreater(row['wall']['mm'],41)
                    self.assertGreater(min(row['gapMm'][:5]),5.3)
                self.assertEqual(waist[kg]['hands-in']['each'][0]['profiles'],2 if kg=='60' else 3)
            self.assertLess(joint['120']['hands-in']['gapMm'][0],5.5)
            self.assertEqual(waist['120']['elbows-high']['each'][0]['profiles'],6)
            self.assertLess(waist['60']['stand']['floor']['mm'],-26)


if __name__=='__main__':
    unittest.main()
