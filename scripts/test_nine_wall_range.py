"""Offline provenance and coverage tests for the unsynchronised reach comparison."""
from cmath import exp
from itertools import product
from math import inf
from types import SimpleNamespace
import unittest

import numpy as np

from scripts import nine_wall_range as study


class InverseGeometry(unittest.TestCase):
    def test_interval_encloses_interior_extremum(self):
        # At either endpoint the first reach clears a wall 99 mm away.
        # At zero rotation its tip reaches 100 mm, between samples.
        hulls = [np.array([[0.,depth],[-5.,0.],[5.,0.]]) for depth in (100.,60.,125.)]
        samples = [(-.25,99.,99.),(.25,99.,99.)]
        mapped = {i:i for i in range(3)}
        discrete = study.classify(hulls,samples)
        box = study.continuous(hulls,samples)
        self.assertEqual(study.groups(discrete,mapped),([2],[0,1],[]))
        self.assertEqual(study.groups(box,mapped),([2],[1],[0]))
        self.assertLessEqual(box[0][0],-1.)
        # A zero-force observation has no finite upper distance bound.
        open_wall = study.classify(hulls,[(0.,99.,inf)])
        self.assertEqual(study.groups(open_wall,mapped),([],[1],[0,2]))

    def test_forward_states_recovered(self):
        # Construct known heights and independently rotate the joint, masses,
        # heel, toe and tips in a complex plane with real vertical coordinate.
        m = SimpleNamespace(weight=900.,gravity=10.,upperMass=54.,flat=.03,
                            upper=(.25,-.03), lower=(.31,.01),
                            sole=[(-.63,-.12),(-.63,.15)],
                            tips=[(-.18,.48),(.08,.44)],stiffness=1000.)
        for pitch in (-.08,.06):
            for delta in (.12,.18):
                lower = exp(1j*(m.flat+pitch))
                upper = lower*exp(-1j*delta)
                centre = .6*complex(*m.upper)*upper-.4*complex(*m.lower)*lower
                height = centre.real-min((complex(*s)*exp(1j*pitch)).real for s in m.sole)
                near,far = sorted(((complex(*p)-complex(*m.lower))*lower).imag for p in m.tips)
                for wall in (far+.01, (near+far)/2, near-.01):
                    force = m.stiffness*sum(max(0.,z-wall) for z in (near,far))
                    both = wall<near
                    feasible = list(study.candidates(m,delta,height,force,both))
                    matches = [(lo,hi) for a,lo,hi in feasible if abs(a-pitch)<1e-9]
                    self.assertTrue(matches)
                    for lo,hi in matches:
                        self.assertAlmostEqual(lo,1000*min(far,wall),places=7)
                        if not force:
                            self.assertEqual(hi,inf)
                        else:
                            self.assertAlmostEqual(hi,1000*(near if both else far),places=7)
                    if force:
                        # Additional nonnegative damping can only widen the bound.
                        damped = study.candidates(m,delta,height,force+3.,both)
                        self.assertTrue(any(abs(a-pitch)<1e-9 and lo<1000*wall<=hi
                                            for a,lo,hi in damped))
        self.assertEqual(list(study.candidates(m,.1,2.,0.,False)),[])


def free_samples(run):
    # Independently join each sample time to the last recorded mode change.
    # Quarter-millisecond units represent both integration grids exactly.
    modes = [(round(e['s']*4000),e['mode']) for e in reversed(run['events'])]
    ticks = list(range(0,48001,100))
    if run['summary']['stage']=='complete':
        ticks.extend(range(48400,96001,400))
    return len(ticks),sum(next(v for t,v in modes if t<=i)=='free' for i in ticks)


class WallRange(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.hand = {(r['shape'],r['mesh']):r['events']
                    for r in study.read('project/nine-hand-review.json')['rows']}
        cls.standing = {(r['shape'],r['kg'],r['mesh']):r['pastIndices']
                        for r in study.read('project/nine-space-audit.json')['standing']}
        cls.profiles = {p['shape']:p for p in study.read('project/nine-profile-link.json')['profiles']}
        cls.motion = {}
        for path in ('nine-row-motion','nine-row-heavy-motion','nine-tall-motion'):
            old = study.read('project/'+path+'.json')
            for r in old['rows']:
                if r['case']=='revised':
                    cls.motion[r['rawHash']] = r

    def test_scope_and_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertCountEqual([(r['shape'],r['kg'],r['mesh'],r['stepMs']) for r in self.rows],
                              product(('short','tall'),(60,120),(28,56),(.25,.5)))
        self.assertEqual(self.profiles['middle']['runs'],[])
        for name in ('middle','continuousTime','physicalFit','loadedFit','synchronized'):
            self.assertIsNone(self.data[name])
        # Preserve the two unmatched cases on the middle drawing.
        for mesh in (28,56):
            self.assertEqual([e['index'] for e in self.hand['middle',mesh]], [18,27])
            self.assertEqual(sum(len(self.hand[k,mesh]) for k in self.profiles),7)

    def test_original_samples(self):
        for r in self.rows:
            profile = self.profiles[r['shape']]
            original, = [v for v in profile['runs'] if v['kg']==r['kg'] and v['stepMs']==r['stepMs']]
            self.assertFalse(original['diagnostic'])
            self.assertEqual(original['recording'],r['rawHash'])
            run = self.motion[r['rawHash']]
            self.assertEqual(run['summary']['endS'],original['endS'])
            self.assertEqual(r['endS'],run['summary']['endS'])
            self.assertEqual(r['stop'],run['summary']['stop'])
            self.assertEqual(r['lastSampleS'],12 if r['stop'] else 24)
            self.assertEqual((r['samples'],r['freeSamples']),free_samples(run))
            self.assertGreater(r['freeSamples'],0)
            if (r['shape'],r['kg'])==('tall',120):
                self.assertEqual(run['summary']['stop'],'No unique final equilibrium')
                self.assertEqual(r['samples'],481)
            else:
                self.assertIsNone(run['summary']['stop'])
                self.assertEqual(r['samples'],601)

    def test_standing_and_bounds(self):
        for r in self.rows:
            prior = self.standing[r['shape'],r['kg'],r['mesh']]
            self.assertEqual(r['standingPastIndices'],prior)
            past,clear = r['pastAllIndices'],r['clearAllIndices']
            for values in (past,clear):
                self.assertEqual(values,sorted(set(values)))
                self.assertTrue(set(values)<=set(range(51)))
            self.assertTrue(set(past).isdisjoint(clear))
            self.assertNotIn(0,past)
            self.assertCountEqual(past+clear+r['uncertainIndices'],range(51))
            for prefix in ('box','allModes'):
                p,c,u = (r[prefix+k+'Indices'] for k in ('Past','Clear','Unknown'))
                self.assertCountEqual(p+c+u,range(51))
                self.assertTrue(set(p)<=set(past))
                self.assertTrue(set(c)<=set(clear))

    def test_original_hit_windows(self):
        for r in self.rows:
            hand = {v['index']:v for v in self.hand[r['shape'],r['mesh']]}
            self.assertCountEqual([e['index'] for e in r['events']],hand.keys())
            for e in r['events']:
                index = e['index']
                prior = hand[index]
                self.assertIn(index,r['standingPastIndices'])
                self.assertIn(r['kg'],prior['pastWallKg'])
                # One time offset can involve several hand or arm parts.
                union = sorted(set().union(*prior['hitOffsets'].values()))
                self.assertEqual(e['hitOffsets'],union)
                self.assertTrue({-1,0,1}<=set(union)<=set(prior['sampledOffsets']))
                past,clear,uncertain = (e[k] for k in
                                        ('pastAllOffsets','clearAllOffsets','uncertainOffsets'))
                self.assertCountEqual(past+clear+uncertain,union)
                self.assertEqual(0 in past,index in r['pastAllIndices'])
                self.assertEqual(0 in clear,index in r['clearAllIndices'])
                self.assertIn(0,e['standingPastOffsets'])
                bp,bc,bu = (e[k] for k in ('boxPastOffsets','boxClearOffsets','boxUnknownOffsets'))
                self.assertCountEqual(bp+bc+bu,union)
                self.assertTrue(set(bp)<=set(past) and set(bc)<=set(clear))
                self.assertEqual(0 in bp,index in r['boxPastIndices'])
                self.assertEqual(0 in bc,index in r['boxClearIndices'])
                self.assertLessEqual(e['centralBestBoxGapBoundMm'],e['bestBoxGapBoundMm'])
                self.assertEqual(e['bestBoxGapBoundMm'] < -1e-5, len(bp)==len(union))
                self.assertIn(0,bp)
                self.assertEqual(len(bc),len(e['boxClearGapLowerMm']))
                if r['shape']=='short' and index==27:
                    self.assertEqual(len(bc),8 if r['kg']==60 else 3)
                    for d in (-12,-11,-10):
                        self.assertIn(d,prior['hitOffsets']['L hand'])
                        self.assertIn(d,e['allModesClearOffsets'])
                        self.assertGreater(e['boxClearGapLowerMm'][bc.index(d)],2.28)
                else:
                    self.assertEqual(bp,union)
                self.assertIn(0,bp)
                if (r['shape'],index)==('short',27):
                    self.assertTrue({-12,-11,-10}<=set(bc))
                    self.assertEqual(len(bc),8 if r['kg']==60 else 3)
                else:
                    self.assertEqual(bp,union)


if __name__=='__main__':
    unittest.main()
