"""Verify the optimum, its refinement and the independently registered cases."""
from itertools import combinations,product
import unittest
import numpy as np

from scripts import packed_results as results

layout,search,balance = results.layout,results.search,results.balance
read = layout.study.maps.layout.read


class Packed(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layouts = read(layout.OUTPUT)
        cls.data = read(results.OUTPUT)

    def test_pruning(self):
        self.assertEqual(self.layouts['sources'],layout.hashes())
        grid = search.grid()
        for j,row in enumerate(self.layouts['rows']):
            self.assertEqual(row,search.solve(grid,j,row['certificate']['points']))
            self.assertLess(row['best'],row['certificate']['upper'])
            for check in row['checks'].values():
                self.assertLess(check['free'],check['cutoff'])
                self.assertLess(check['remaining'],check['initial'])
        self.assertLess(self.layouts['rows'][1]['best'],self.data['needed'])
        self.assertGreater(self.layouts['rows'][0]['best'],self.data['needed'])

    def test_bitsets_against_enumeration(self):
        rng = np.random.default_rng(720)
        for _ in range(4):
            groups = []
            for n in (11,13,17):
                lo = rng.integers(0,25,(n,3))
                hi = lo+rng.integers(4,13,(n,3))
                groups.append((np.column_stack((lo,hi)),np.sort(rng.normal(size=n))[::-1]))
            def separated(a,b):
                return any(a[i+3]+2<=b[i] or b[i+3]+2<=a[i] for i in (0,1))
            best = -np.inf
            for xyz in product(*(range(len(v)) for v,_ in groups)):
                boxes = [v[i] for (v,_),i in zip(groups,xyz)]
                if all(separated(a,b) for a,b in combinations(boxes,2)):
                    best = max(best,sum(w[i] for (_,w),i in zip(groups,xyz)))
            chosen,score = search.triple(*groups)
            self.assertTrue(all(separated(a,b) for a,b in combinations(chosen,2)))
            self.assertAlmostEqual(score,best)

    def test_refinement(self):
        coarse,fine = self.layouts['cases']
        self.assertEqual(fine['items'],layout.refine(coarse['items'],self.layouts['depths']))
        for c in (coarse,fine):
            for check in c['checks']:
                for key,n in [('poses',17),('motion',7910)]:
                    self.assertEqual(check[key]['drawings'],3*n)
                    self.assertEqual(check[key]['profiles'],{'hip-broad':n,'chest-broad':n})
            for b in c['items']:
                if b['key'] not in search.search.KEYS:
                    self.assertEqual(b,search.search.reference()[b['index']])
            for a,b in combinations(c['items'],2):
                gap = np.abs(np.subtract(a['centre'],b['centre']))-np.add(a['mm'],b['mm'])/2
                both = a['centre'][2]<0 and b['centre'][2]<0
                self.assertGreaterEqual(gap.max(),2 if both else 1.5)
        for b,record in zip([b for b in fine['items'] if b['centre'][2]<0],self.layouts['depths'],strict=True):
            self.assertEqual(b['key'],record['key'])
            self.assertLess(b['centre'][2]+b['mm'][2]/2+1,min(record['limits']))

    def test_registration(self):
        self.assertEqual(self.data['sources'],results.hashes())
        rows = self.data['rows']
        self.assertEqual(len(rows),12)
        for r in rows:
            self.assertLess(r['forwardMm'],r['floors']['waist'])
            if r['location']=='centred':
                self.assertLess(r['forwardMm'],r['floors']['hip'])
            for mm,w in zip(self.data['shifts'],r['attempts'].get('hip',[])):
                if w:
                    self.assertFalse(w['soft'])
                    self.assertGreater(w['wallGapMm'],160)
                    self.assertGreaterEqual(w['share'],.1)
                    self.assertAlmostEqual(w['depthMm'],mm)
                    self.assertAlmostEqual(w['angleRad'],self.data['angle'])
                    self.assertLess(abs(w['verticalMm']),1e-8)
                    self.assertLess(max(w['residuals'].values()),1e-7)
                    self.assertLess(w['wrenchError'],1e-7)
        light,heavy = [r for r in rows if r['name']=='refined' and r['location']=='front']
        self.assertEqual([sum(bool(w) for w in r['attempts']['hip']) for r in (light,heavy)],[9,2])
        for r in (light,heavy):
            self.assertTrue(all(r['attempts']['hip'][-2:]))
        self.assertLess(heavy['forwardMm']-13*heavy['missingKg']/24,heavy['floors']['hip'])
        self.assertAlmostEqual(heavy['attempts']['hip'][-1]['share'],.10193739)

    def test_recompute(self):
        import json
        self.assertEqual(self.data,json.loads(json.dumps(results.report())))
