"""Independent checks for the optimistic motion and balance bounds."""
from itertools import product
from math import fsum
import unittest
import numpy as np
from scripts import lateral_report as r

space,m = r.space,r.prior.m


class LateralTest(unittest.TestCase):
    def test_relaxation_keeps_every_clear_translation(self):
        # Exact brute force at fractional corners in a small synthetic domain.
        rng = np.random.default_rng(234)
        points = rng.uniform(.01,7.99,size=(75,3))
        grid = np.zeros((8,8,8),dtype=np.uint8)
        grid[tuple(points.astype(int).T)] = 1
        prefix = space.integrals(grid)
        for dims,free in product(((3.,4.,3.),(2.6,4.,4.5),(1.,3.,4.),(8.,8.,8.)),(False,True)):
            results = list(space.possible(prefix,dims,1,free))
            values = [np.arange(0,8-w+.001,.5) for w in dims]
            if not free:
                values[0] = [0.]
            for corner in product(*values):
                if ((points>corner)&(points<np.add(corner,dims))).all(axis=1).any():
                    continue
                self.assertTrue(results)
                lower = (corner[0],corner[1]-150+dims[1]/2,corner[2]+342+dims[2]/2)
                for k,v in zip('xyz',lower,strict=True):
                    a,b = results[0][k]
                    self.assertLessEqual(a,v+1e-10)
                    self.assertGreaterEqual(b,v-1e-10)

    def test_sides_and_boundaries(self):
        grid = np.zeros((10,10,10),dtype=np.uint8)
        grid[1,:,:] = 1
        prefix = space.integrals(grid)
        self.assertFalse(list(space.possible(prefix,(4,4,4),1,False)))
        free, = space.possible(prefix,(4,4,4),1,True)
        self.assertEqual(free['x'],[1,6])
        grid[7,:,:] = 1
        self.assertFalse(list(space.possible(space.integrals(grid),(7,4,4),1,True)))

    def test_report_and_pitch(self):
        data = m.read(r.OUTPUT)
        self.assertEqual(data['sources'],r.hashes())
        short,middle = (data['profiles'][k] for k in ('short','middle'))
        self.assertEqual((short['excluded'],middle['excluded']),(14,0))
        self.assertEqual(data['frames'],dict(selection=17,sample=662,between=7248))
        checks = short['checks']
        for name in ('centred','separated','wider','expanded','fineOnly'):
            self.assertEqual(checks[name]['frontGroups'],[0,8,9])
            self.assertAlmostEqual(checks[name]['frontKgMax'],4.8)
        self.assertEqual(checks['coarseOnly']['frontGroups'],[0,2,8,9])
        self.assertGreater(checks['sample']['z'][1],0)
        self.assertLess(checks['expanded']['z'][1],-130.34)
        profiles = {p['id']:p for p in m.profiles()}
        for key,row in data['profiles'].items():
            box = row['expanded']
            self.assertEqual(r.summary(box),{k:v for k,v in row['checks']['expanded'].items() if k!='settings'})
            self.assertEqual([v['kg'] for v in box['groups']],[i['kg'] for i in space.search.inventory()])
            self.assertAlmostEqual(fsum(max(t['z'][1] for t in v['orientations'])*v['kg']
                                        for v in box['groups'])/box['kg'],box['z'][1])
            self.assertEqual(r.limits(profiles[key],box),row['limits'])
        # A finer angular partition must preserve the exclusion.
        fine = r.limits(profiles['short'],short['expanded'],320)
        for a,b in zip(short['limits'],fine,strict=True):
            self.assertGreater(a['shortfallMm'],6.8)
            self.assertGreaterEqual(b['minDepthMm'],a['minDepthMm']-1e-5)

    def test_positive_controls(self):
        # The inverse bound must retain all 14 known static equilibria on
        # this model, including both body origins at the highest mass.
        p, = [v for v in m.profiles() if v['id']=='short']
        layout, = [v['layout'] for v in m.read('project/divided-cases.json')['runs'] if v['search']['margin']==2]
        x,y,z = layout['centre']
        box = dict(kg=layout['kg'],y=[y,y],z=[z,z])
        for row in r.prior.pb.references():
            for k in ('hip','waist'):
                self.assertTrue(r.prior.balance.evaluate(p,k,row,layout)['balanced'])
                self.assertLessEqual(r.pitch.necessary(row,p,k,box)['minDepthMm'],z)
