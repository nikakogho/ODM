"""Ledger consistency, direct equilibrium controls and uncertainty coverage."""
from copy import copy
from itertools import product
from math import cos,fsum,prod,sin
import unittest
import numpy as np
from scripts import weight_report as r

w,b = r.cases,r.bound
p = w.pitch


class WeightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = p.m.read(r.OUTPUT)
        runs,mesh = w.sources()
        cls.base = runs['wide']
        cls.designs = dict(w.designs(runs,mesh))
        cls.short = r.profile()
        cls.ref = b.control()

    def test_ledger_and_archive(self):
        self.assertEqual(self.data['sources'],r.hashes())
        self.assertEqual(len(self.designs),19)
        ref = self.ref
        rows = w.prior.bounds.old.search.volume.entries()
        self.assertEqual(len(rows),17)
        for name,ids in zip(w.LABELS,w.IDS,strict=True):
            kg = w.masses(self.base,{name:.25})
            delta = .25*fsum(self.base['groups'][i]['kg'] for i in ids)
            new = w.reference(ref,fsum(kg))
            self.assertAlmostEqual(new['upperKg']-ref['upperKg'],delta)
            self.assertEqual(new['lowerKg'],ref['lowerKg'])
            self.assertAlmostEqual(p.pb.frame(new).weight-p.pb.frame(ref).weight,delta*ref['gravity'])
        self.assertEqual(sum(t['name'].find('caliper')>=0 for t in rows),4)
        price = p.m.read('project/budget.json')['caliperComparison']
        self.assertEqual((price['model'],price['qty'],price['unit']),('PFS47AF',4,677.28))
        self.assertAlmostEqual(price['additional'],2709.12)
        self.assertAlmostEqual(price['withPaid'],3125.41)
        self.assertIsNone(price['total'])

    def test_geometries_at_nominal_mass(self):
        prev = p.m.read(w.prior.OUTPUT)
        update = p.m.read(w.pairs.OUTPUT)
        for row in prev['sensitivity']+update['balance']:
            ids = row.get('groups') or [row['group']]
            if 'groups' in row and ids[0] in (1,2,7):
                continue
            label = w.LABELS[w.IDS.index(tuple(ids))]
            name = label+('-five' if row['scale']==.95 else '-ten')
            actual = w.envelope(self.base,self.designs[name],w.masses(self.base,{}))
            for axis in ('y','z'):
                np.testing.assert_allclose(actual[axis],row['box'][axis],rtol=1e-12)

    def test_force_bound_and_known_solutions(self):
        # Independently solve for the line force at actual perturbed masses,
        # sample the midpoint disk, and verify the upper wall-moment bound.
        low,high = 32.8468,37.8268
        params = p.contact(w.reference(self.ref,high))
        _,mid,radius,_,_,neutral,lo,hi = params
        lower = w.reference(self.ref,low)
        W = p.pb.frame(lower).weight
        angles = np.linspace(lo,hi,81)
        wall = b.wall(params,angles,angles,16,W)
        count = 0
        for kg in (low,35.3368,high):
            ref = w.reference(self.ref,kg)
            f = p.pb.frame(ref)
            for i,a in enumerate(angles):
                for az,shift in product(np.linspace(0,6,8),(-.02,0,.02)):
                    trial = copy(f)
                    trial.neutral = neutral+shift
                    trial.mid = p.V.add(mid,[0,radius*cos(az),radius*sin(az)])
                    _,loads = p.pb.support(trial,a)
                    normal = sum(loads)
                    if min(loads)<.1*normal:
                        continue
                    count += 1
                    moment = (normal*p.pb.y(p.V.sub(trial.eye,trial.mid),a)
                              +(loads[0]-loads[1])*trial.span*cos(a-trial.neutral)/2)
                    self.assertLessEqual(moment,wall[i]+1e-7)
            # Use an earlier centre with varied weight as a positive
            # static control. No claim of motion or clearance.
            layout = dict(kg=kg,centre=[0,149.8,-7.9027],items=[dict(centre=[0,149.8,-7.9027],mm=[1,1,1])])
            for key in r.ORIGINS:
                self.assertTrue(p.old.prior.balance.evaluate(self.short,key,ref,layout)['balanced'])
                self.assertLess(b.evaluate(self.short,key,[dict(kg=kg,y=[149.8]*2,z=[-7.9027]*2)]),0)
        self.assertGreater(count,600)

    def test_reproduction_and_refinement(self):
        self.assertEqual(self.data['single'],r.single(self.base,self.designs,self.short))
        self.assertEqual(sum(v['excluded'] for row in self.data['single'].values() for v in row.values()),17100)
        cover = r.continuous(self.base,self.designs['original'],self.short)
        self.assertAlmostEqual(fsum(prod((h-l)/.2 for l,h in v['intervals']) for v in cover),1)
        self.assertTrue(all(min(v['minMm'])>0 for v in cover))
        samples = [w.envelope(self.base,self.designs['battery-ten'],w.masses(self.base,{'caliper':x}))
                   for x in (-.25,-.24)]
        for a,c in zip(r.check(self.short,samples),r.check(self.short,samples,1920,32),strict=True):
            self.assertGreater(a,.25)
            self.assertGreaterEqual(c,a-1e-6)
        for key in ('original','gear-ten','battery-ten'):
            for sweep in self.data['joint']:
                row = sweep['results'][key]['closest']
                factors = {k:v*sweep['amplitude'] for k,v in zip(sweep['labels'],row['signs'],strict=True)}
                box = w.envelope(self.base,self.designs[key],w.masses(self.base,factors))
                self.assertEqual(r.check(self.short,[box]),row['mm'])
        self.assertEqual(self.data['priorities'],r.priorities(self.base,self.designs,self.short))
