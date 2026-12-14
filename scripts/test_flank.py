"""Static controls and independent checks of the relaxed geometry."""
import unittest
from itertools import product
from math import fsum
import numpy as np
from scripts import flank_report as r

f = r.pitch


class FlankTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = f.m.read(r.OUTPUT)
        cls.runs = cls.data['cases']
        cls.short, = [p for p in f.m.profiles() if p['id']=='short']

    def test_saved_results(self):
        self.assertEqual(self.data['sources'],r.hashes())
        self.assertEqual((self.data['motion'],self.data['selection']),(7910,17))
        self.assertEqual({k:t['excluded'] for k,t in self.runs.items()},
                         dict(regular=12,wide=10,coarse=0,fine=10,hollow=0,five=0,ten=0))
        self.assertEqual(self.runs['fine']['groups'],self.runs['wide']['groups'])
        for key,case in self.runs.items():
            self.assertEqual([t['kg'] for t in case['groups']],[t['kg'] for t in r.bounds.old.search.inventory()])
            self.assertEqual(r.limits(case),case['limits'])
            self.assertGreaterEqual(case['individualMax'],case['z'][1])
            for point in case['conflicts']:
                rows = point['rows']
                # Enumerate each possible sole occupant of the common point.
                best = max(fsum(v['kg']*(v['best'] if i==j else v['without'])
                                for i,v in enumerate(rows)) for j in range(len(rows)))
                self.assertAlmostEqual(point['lossKgMm'],fsum(v['kg']*v['best'] for v in rows)-best)
        for name in ('regular','wide'):
            case = self.runs[name]
            for row in r.limits(case,320)[:2]:
                self.assertGreater(row['minDepthMm']-case['individualMax'],3.5)
                self.assertGreater(row['shortfallMm'],11.6)

    def test_counterfactuals(self):
        self.assertEqual(r.sensitivity(self.runs),self.data['sensitivity'])
        for key in ('five','ten'):
            combined = r.mixed(self.runs['wide'],self.runs[key],list(range(10)))
            for axis in ('y','z'):
                self.assertTrue(np.allclose(combined[axis],self.runs[key][axis]))
        self.assertEqual([(v['scale'],v['groups']) for v in self.data['sensitivity']
                          if all(t['shortfallMm']<0 for t in v['limits'])],
                         [(.95,[2]),(.9,[1]),(.9,[2])])

    def test_contact_envelope_at_known_solutions(self):
        layout, = [v['layout'] for v in f.m.read('project/divided-cases.json')['runs'] if v['search']['margin']==2]
        _,y,z = layout['centre']
        for ref in f.pb.references():
            params = f.contact(ref)
            frame,_,_,_,_,_,lo,hi = params
            for k in ('hip','waist'):
                sol = f.old.prior.balance.evaluate(self.short,k,ref,layout)
                self.assertTrue(sol['balanced'])
                l,u = sol['angles']
                self.assertTrue(lo<=l<=hi)
                self.assertGreaterEqual(f.external(params,l,l)+1e-7,-f.bounds.spring(frame,u-l))
                check = f.necessary(ref,self.short,k,dict(kg=layout['kg'],y=[y,y],z=[z,z]))
                self.assertLessEqual(check['minDepthMm'],z)

    def test_external_moment_covers_direct_contact_samples(self):
        valid = 0
        for ref in f.pb.references():
            params = f.contact(ref)
            frame,mid,radius,normal,fraction,neutral,lo,hi = params
            for l,angle,share in product(np.linspace(lo,hi,61),(-.02,0,.02),(.5,.75,1)):
                N = normal*share
                diff = -frame.law.wall_stiffness_n_per_m*frame.span*.5*np.sin(l-neutral+angle)
                if abs(diff)>N*fraction:
                    continue
                valid += 1
                arm = f.pb.y(f.V.sub(frame.eye,mid),l)+radius
                base = f.V.sub(f.V.scale(frame.joint,frame.upper),frame.eye)
                moment = N*arm+diff*frame.span*.5*np.cos(l-neutral+angle)+frame.weight*f.pb.z(base,l)
                self.assertLessEqual(moment,f.external(params,l-.0001,l+.0001)+1e-8)
        self.assertGreater(valid,100)
