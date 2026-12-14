"""Independently check the placements, outcome counts, mass ledger and static roots."""
from itertools import combinations
import unittest
from unittest.mock import patch
import numpy as np
from scripts import adjust_results as results

study,cargo = results.study,results.cargo
read = study.maps.layout.read


class Adjustment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layout = read(study.OUTPUT)
        cls.statics = read(results.OUTPUT)
        cls.cases = {s['name']:s for s in cls.layout['settings']}

    def test_layouts(self):
        self.assertEqual(self.layout['sources'],study.hashes())
        self.assertEqual(self.statics['sources'],results.hashes())
        grids = {k:study.archive.decode(v) for k,v in self.layout['surfaces'].items()}
        shared = np.minimum.reduce(list(grids.values()))
        np.testing.assert_array_equal(shared,study.archive.decode(read(study.archive.OUTPUT)['rows']))
        order,settings = study.settings(grids['short'],shared)
        self.assertEqual(order,self.layout['order'])
        for c in settings+study.rearrange(grids):
            self.assertEqual(c,{k:v for k,v in self.cases[c['name']].items() if k!='checks'})
            for a,b in combinations(c['items'],2):
                gap = np.abs(np.subtract(a['centre'],b['centre']))-np.add(a['mm'],b['mm'])/2
                self.assertGreaterEqual(gap.max(),2 if a['centre'][2]<0 and b['centre'][2]<0 else 1.5)
            for i in (0,1,9,10):
                self.assertEqual(c['items'][i],study.search.reference()[i])
        close = self.cases['close']['items']
        for p,g in grids.items():
            self.assertEqual(study.allowance(g,close),self.layout['offsets'][p])
        self.assertEqual(study.allowance(shared,close),dict(gear=45,limiter=8,brake=17,power=3))

    def test_clearance(self):
        for name,c in self.cases.items():
            self.assertEqual([q['margin'] for q in c['checks']],[0,1])
            for q in c['checks']:
                for stage,n in [('motion',7910),('poses',17)]:
                    x = q[stage]
                    self.assertEqual(x['drawings'],3*n)
                    self.assertEqual(sum(x['profiles'].values()),x['overlap'])
                    if name=='close':
                        self.assertEqual(x['profiles'],{'hip-broad':n,'chest-broad':n})
                    elif name in ('together','separate'):
                        self.assertEqual(x['overlap'],0)
                    elif name=='both':
                        self.assertFalse(set(x['profiles']) & {'hip-broad','chest-broad'})
                    else:
                        self.assertNotIn(name,x['profiles'])

    def test_ledger(self):
        self.assertEqual(len(self.statics['rows']),114)
        self.assertEqual(self.statics['sample'],28)
        hits = []
        for row in self.statics['rows']:
            items = self.cases[row['name']]['items']
            i = [23.26,23.46].index(row['placedKg'])
            weight = [b['kg'][i] for b in items]+[row['missingKg']]
            self.assertAlmostEqual(sum(weight),24)
            points = [b['centre'] for b in items]+[[0,*self.statics['locations'][row['placement']]]]
            np.testing.assert_allclose(np.average(points,axis=0,weights=weight),
                                       [0,row['heightMm'],row['forwardMm']],atol=1e-9)
            for key in ('hip','waist'):
                w = row[key]['witness']
                if w:
                    self.assertGreaterEqual(row['forwardMm'],row[key]['minDepthMm'])
                    self.assertGreater(w['minimumShare'],.1)
                    self.assertLess(max(w['residuals'].values()),1e-7)
                    if row['kg']==60:
                        hits.append((row['name'],row['placement'],key))
        self.assertEqual(hits,[('close',label,'hip') for label in ('edge','edge','front','front')])

    def test_registration(self):
        from scripts import adjust_registration as registration
        report = read(registration.OUTPUT)
        self.assertEqual(report,registration.report())
        self.assertEqual([r['shortfallMm']>0 for r in report['rows']],
                         [False,True,True,True,True,True])
        # Independent force calculation at the zero and extreme allowed offsets.
        p = registration.pitch
        _,_,params,_ = p._inputs(tuple(sorted(p.hashes().items())))
        f,mid,radius,_,fraction,neutral,_,_ = params
        left,right,lower = registration.torque(params)
        from math import sin,cos
        for i in range(0,len(left),37):
            angle = (left[i]+right[i])/2
            for dz in (-radius,0.,radius):
                from copy import copy
                test = copy(f)
                test.mid = p.V.add(mid,(0,dz*sin(angle),dz*cos(angle)))
                _,loads = results.pb.support(test,angle)
                normal = sum(loads)
                lever = p.V.sub(f.eye,mid)
                diff = max(0,-f.law.wall_stiffness_n_per_m*f.span/2*sin(angle-neutral-.02))
                torque = normal*results.pb.y(lever,angle)+min(fraction*normal,diff)*f.span/2
                torque += f.weight*results.pb.z(p.V.sub(p.V.scale(f.joint,f.upper),f.eye),angle)
                self.assertGreaterEqual(-torque,lower[i])

    def test_static_reproduction(self):
        # Recreate all three control frames before verifying every endpoint.
        refs = {r['kg']:r for r in cargo.references()}
        profiles = {p['id']:p for p in cargo.model.profiles()}
        with patch.object(cargo.model,'configuration',cargo.configuration), \
                patch.dict(cargo.pitch.bounds.PLAN,midpointRadiusM=cargo.RADIUS_M):
            tests = {k:results.contact(r) for k,r in refs.items()}
            for row in self.statics['rows']:
                kg = row['kg']
                limits = results.check(refs[kg],profiles[row['profile']],tests[kg],row)
                for key in ('hip','waist'):
                    self.assertEqual(limits[key],row[key])
