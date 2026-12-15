"""Offline independent tests for a translating cube confined to one half."""
from itertools import product
from math import ceil
import unittest

from scripts import nine_region_access as study


def cube(p,k):
    return set(product(*(range(x,x+k) for x in p)))


def sweep(cells,k):
    # An origin is valid exactly when k cubed source cells cover it.
    counts = {}
    for p in cells:
        for o in product(*(range(x-k+1,x+1) for x in p)):
            counts[o] = counts.get(o,0)+1
    valid = {p for p,n in counts.items() if n==k**3}
    parent = dict(zip(valid,valid))
    def root(a):
        while a!=parent[a]:
            a = parent[a]
        return a
    for a in sorted(valid):
        for i in range(3):
            b = a[:i]+(a[i]-1,)+a[i+1:]
            if b in valid:
                parent[root(a)] = root(b)
    groups = {}
    for a in valid:
        groups.setdefault(root(a),set()).update(cube(a,k))
    return valid,list(groups.values())


class RegionAccess(unittest.TestCase):
    def test_limited_corridor(self):
        cells = cube((0,0,0),2) | cube((3,0,0),2) | {(2,0,0)}
        self.assertEqual(len(study.components(cells,1)),1)
        pair = study.components(cells,2)
        self.assertEqual([len(s) for o,s in pair],[8,8])
        self.assertEqual(pair[0][0],[(0,0,0)])
        self.assertFalse(study.components(cells,3))

    def test_overlapping_cubes_without_allowed_translation(self):
        cells = cube((0,0,0),2) | cube((1,1,1),2)
        groups = study.components(cells,2)
        self.assertEqual(len(groups),2)
        self.assertEqual(len(groups[0][1]&groups[1][1]),1)
        self.assertEqual(len(groups[0][1]|groups[1][1]),15)

    def test_full_block(self):
        for k in range(1,5):
            group, = study.components(cube((1,2,3),4),k)
            self.assertEqual((len(group[0]),len(group[1])),((5-k)**3,64))

    def test_region(self):
        d = study.read(study.OUTPUT)
        f = study.read(study.region.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual([r['edgeCells'] for r in d['rows']],list(range(1,6)))
        cells = set(map(tuple,f['cells']))
        for row in d['rows']:
            valid,groups = sweep(cells,row['edgeCells'])
            self.assertEqual(len(groups),row['components'])
            self.assertEqual(len(valid),row['origins'])
            every = set().union(*groups)
            self.assertEqual(len(every),row['allCovered'])
            self.assertEqual(len(cells-every),row['notCovered'])
            best = max(map(len,groups),default=0)
            self.assertEqual(best,row['bestCovered'])
            self.assertEqual(len(every)-best,row['otherOnly'])
            self.assertAlmostEqual(best*f['stepMm']**3/1000,row['bestMl'])
            if not best:
                self.assertIsNone(row['centerMm'])
                self.assertIsNone(row['shiftMm'])
                self.assertIsNone(row['pairedShiftMm'])
                self.assertEqual(row['sharedFaces'],0)
                continue
            chosen, = [s for s in groups if len(s)==best]
            self.assertEqual(row['sharedFaces'],sum(p[0]==23 for p in chosen))
            for i in range(3):
                delta = (sum(p[i] for p in chosen)/best-sum(p[i] for p in cells)/len(cells))*f['stepMm']
                self.assertAlmostEqual(row['shiftMm'][i],delta)
                self.assertAlmostEqual(row['pairedShiftMm'][i],delta if i else 0.)
        for k in ('physicalFit','loadedMotion','installedVolume','actualPacking'):
            self.assertIsNone(d[k])

    def test_earlier_inventory(self):
        d = study.read(study.OUTPUT)
        ref = study.read(study.scope.OUTPUT)
        for name,values in d['basis'].items():
            demand = max(v['perSideMl']['maximum'] for r in ref['rows'] for v in r['labels'] if v['basis']==name)
            self.assertEqual(demand,values['peakMl'])
            needed = ceil(1000*demand/d['stepMm']**3)
            for row in d['rows']:
                c = row['comparisons'][name]
                self.assertEqual(c['roomCells'],row['bestCovered']-needed)
                self.assertAlmostEqual(c['equivalentGrams'],82*row['bestMl']/values['mlPerM'])
