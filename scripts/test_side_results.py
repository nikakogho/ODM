from hashlib import sha256
import json
import unittest
import numpy as np
from scripts import side_results as study


class SideTest(unittest.TestCase):
    def test_certificates(self):
        report = json.loads((study.ROOT/study.OUTPUT).read_bytes())
        archive = (study.ROOT/study.PROOF).read_bytes()
        self.assertEqual(report['proofDigest'],sha256(archive).hexdigest())
        self.assertEqual(report['sources'],study.hashes())
        self.assertEqual(report['needed'],-58.834266)
        self.assertEqual((report['frontMm'],report['slope'],report['planeMm']),(263.5,.057,-148))
        self.assertEqual(len(report['samples']),6)
        boxes = study.old.search.reference()
        for row,delta in zip(report['rows'],[.054,3.327,1.817,5.260],strict=True):
            j = [23.26,23.46].index(row['placedKg'])
            proof = json.loads(archive)[row['marginMm']]
            self.assertEqual(proof['marginMm'],row['marginMm'])
            self.assertEqual(set(proof['groups']),set(study.cells.GROUPS))
            self.assertAlmostEqual(24-sum(b['kg'][j] for b in boxes),row['unassignedKg'])
            total = row['unassignedKg']*(263.5+.057*420)
            total += sum(b['kg'][j]*(b['centre'][2]+.057*b['centre'][1])
                         for b in boxes if b['key'] not in proof['groups'])
            for i,k,v in row['points']:
                self.assertTrue(0<=i<len(proof['x']) and 0<=k<len(proof['y']) and v>=0)
                total += v
            for name,group in proof['groups'].items():
                mass = sum(b['kg'][j] for b in boxes if b['key']==name)
                best = group['free']*mass
                for x,y,a,b,score in group['tiles']:
                    self.assertTrue(0<=x<=a<=len(proof['x']) and 0<=y<=b<=len(proof['y']))
                    cost = sum(v for i,k,v in row['points'] if x<=i<a and y<=k<b)
                    best = max(best,score*mass-cost)
                self.assertAlmostEqual(best,row['groups'][name])
                total += best
            self.assertAlmostEqual(total/24+1e-6,row['upper'])
            self.assertAlmostEqual(report['needed']-row['upper'],row['shortfallMm'])
            self.assertAlmostEqual(row['shortfallMm'],delta,places=3)

    def test_window(self):
        a = np.random.default_rng(4).integers(-150,100,(12,10))
        for axis in (0,1):
            for n in (1,2,5,6,10):
                expected = np.lib.stride_tricks.sliding_window_view(a,n,axis=axis).min(-1)
                np.testing.assert_array_equal(study.limits.window(a,n,axis),expected)

    def test_depth_gaps(self):
        grid = np.zeros((3,570,770),np.uint8)
        grid[1,1,[10,768,769]] = 1
        prefix = study.cells.space.bounds.old.integrals(grid)
        bins = study.cells.intervals(prefix,(6,3,3),False)
        self.assertEqual(bins[0,0],765-420)
        self.assertEqual(bins[0,1],767-420)
