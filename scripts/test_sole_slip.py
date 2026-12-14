"""Test contact direction, moment balance and the static length comparison."""
import unittest
from hashlib import sha256

from scripts import equal_length as equal

line,study,read = equal.line,equal.study,equal.read
slip,path = study.slip,study.path


class SoleSlip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = read(study.OUTPUT)
        cls.length = read(line.OUTPUT)
        cls.duplicate = read(equal.OUTPUT)

    def test_manifest(self):
        hashes = self.duplicate['sources']
        self.assertGreaterEqual(len(hashes),190)
        self.assertIn('scripts/equal_length.py',hashes)
        for k,v in hashes.items():
            self.assertEqual(sha256((path.ROOT/k).read_bytes()).hexdigest(),v,k)
        for d in (self.results,self.length):
            self.assertEqual(d['sources'],{k:hashes[k] for k in d['sources']})
        expected = {(kg,k,mu) for kg in (60,90,120) for k in ('short','middle','tall') for mu in study.FRICTION}
        for r in (self.results,self.length,self.duplicate):
            self.assertEqual(len(r['cases']),45)
            self.assertEqual({(v['kg'],v['profile'],v['mu']) for v in r['cases']},expected)

    def test_both_slip_signs(self):
        ref = next(v for v in read(path.OUTPUT)['cases'] if v['kg']==120 and v['profile']=='middle')
        m = path.pitch.Model(**ref['model'])
        trial = list(slip.solve(m,.05,200))
        self.assertEqual({v['direction'] for v in trial},{0,1,-1})
        for v in trial:
            H,force = v['horizontal'],v['ground']
            self.assertAlmostEqual(H+v['normal'],sum(v['rows']),places=6)
            self.assertLessEqual(abs(H),.05*force+1e-7)
            self.assertAlmostEqual(H*v['delta'],-.05*force*abs(v['delta']),places=8)
            self.assertAlmostEqual(v['s'],slip.location(m,v))
            if v['direction']==0:
                self.assertEqual(v['delta'],0.)
            else:
                self.assertGreater(v['delta']*v['direction'],0)
            # Evaluate pitch using a moment about the joint, not the centre.
            a = v['lower']
            y,z = slip.turn(m.lower,a)
            ey,ez = slip.turn(m.eye,a)
            t = (ey-y)*v['normal']-(ez-z)*(m.weight-force)
            t -= sum(n*(slip.turn(tip,a)[0]-y) for n,tip in zip(v['rows'],m.tips))
            t += (v['centre']-z)*m.weight-(v['y']+y)*H-force*(v['contact']-z)
            self.assertAlmostEqual(t,0.,places=6)

    def test_refinement(self):
        for r in self.results['cases']:
            a,b = r['coarse'],r['fine']
            self.assertLess(r['maxDifferenceMm'],.042)
            self.assertLess(b['maxStepMm'],a['maxStepMm'])
            self.assertAlmostEqual(a['netMm'],b['netMm'],places=6)
            self.assertLessEqual(b['incrementalWorkJ'],1e-8)
            for v in (a,b):
                self.assertEqual(v['backMm']>1e-6,r['kg']==120 and r['mu']<=.05)
                self.assertAlmostEqual(v['netMm'],v['forwardMm']-v['backMm'])
                self.assertEqual(v['regimes'][-1][-1],v['steps'])
                self.assertGreater(v['sustainedSplit'],0.)

    def test_elastic_term(self):
        # Inverting the static law must reconstruct the measured chord.
        m = path.pitch.Model(**read(path.OUTPUT)['cases'][0]['model'])
        cable = dict(ea_n=1.6e6,termination_stiffness_n_per_m=7e5,available_length_each_m=25.)
        for f in (0.,.5,.94,1.):
            q = m.balance(f)
            paid,tension,chord = line.measure(m,q,f,cable,.35)
            self.assertAlmostEqual(chord,paid*(1+tension/cable['ea_n'])+
                                   tension/cable['termination_stiffness_n_per_m'])
            if f:
                self.assertGreater(chord,paid)
            else:
                self.assertEqual(paid,chord)

    def test_paid_lengths(self):
        for r,d in zip(self.length['cases'],self.duplicate['cases'],strict=True):
            self.assertEqual((r['kg'],r['profile'],r['mu']),(d['kg'],d['profile'],d['mu']))
            for key in ('coarse','fine'):
                a,t = r[key],d[key]
                self.assertGreater(a['minimumTensionStepN'],0.)
                self.assertAlmostEqual(a['takeupMm']-a['payoutMm'],a['startMm']-a['endMm'])
                self.assertEqual(a['payoutMm']>0,r['mu']>=.3)
                self.assertEqual(t is not None,r['mu']>=.3)
                if t:
                    self.assertLess(t['fraction'],t['firstSlip'])
                    self.assertAlmostEqual(t['fraction'],d['fine']['fraction'],places=8)
                    self.assertLess(t['errorMm'],1e-7)
                    self.assertAlmostEqual(t['paidMm'],a['endMm'])
                    self.assertLess(t['earlierN'],t['finalN'])
                    self.assertGreater(t['floorN'],0.)
                    self.assertAlmostEqual(t['floorN'],(1-t['fraction'])*(r['kg']+30)*9.80665)
            for k in ('lineN','linear','angular'):
                self.assertLess(r['errors'][k],1e-6)


if __name__=='__main__':
    unittest.main()
