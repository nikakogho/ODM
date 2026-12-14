import json
import unittest

import numpy as np

from scripts import posture_pelvis as pelvis, posture_stiffness as energy

bounds,side = pelvis.bounds,energy.side
pb,m,V = bounds.pb,bounds.m,bounds.V


class PostureTest(unittest.TestCase):
    def test_controls(self):
        for row in pb.references():
            point = pb.control(row)
            self.assertLess(max(point['errors'].values()),1e-7)
            self.assertLess(point['pitchErrorRad'],.00011)
            self.assertLess(point['positionErrorM'],4e-6)
            self.assertLess(point['shareError'],.00018)
            self.assertGreater(point['result']['share'],.29)
            self.assertEqual(row['reproduced'],row['kg'] in (60,110,120))

    def test_continuous_bounds(self):
        study = bounds.report()
        self.assertEqual(json.loads(json.dumps(study)),m.read('project/posture-bounds.json'))
        self.assertEqual(len(study['cases']),28)
        self.assertLess(max(r['envelope']['momentCeilingNm'] for r in study['cases']
                            if r['follow']=='trunk'),-27)
        tight = pelvis.report()
        self.assertEqual(tight,m.read('project/posture-pelvis.json'))
        self.assertEqual(len(tight['rows']),56)
        self.assertTrue(all(r['excluded'] for r in tight['rows'] if r['kg']==60 or r['mode']=='registered'))
        self.assertTrue(any(not r['excluded'] for r in tight['rows']))
        for r in tight['rows']:
            self.assertEqual(r['excluded'],r['momentCeilingNm']<0)

    def test_against_direct_moments(self):
        # At actual body angles, let the wall reaction act at the bottom contact
        # even if the law would assign some to the upper contact.
        study = m.read('project/posture-bounds.json')
        middle = m.profiles()[0]
        for row in pb.references():
            f = pb.frame(row)
            for origin in ('hip','waist'):
                c,_ = m.uniform(m.configuration(f.kg),middle,origin)
                ceiling, = [v['middle']['momentCeilingNm'] for v in study['cases']
                            if v['kg']==f.kg and v['origin']==origin and v['follow']=='trunk']
                for l in np.linspace(*f.limits,21):
                    s = pb.state(f,c,l)
                    n = sum(s['loads'])
                    worst = s['moment']+s['loads'][1]*f.span*np.cos(l-f.neutral)
                    self.assertGreater(n,0)
                    self.assertLess(worst,ceiling)

    def test_clear_and_crossed_drawings_survive_reduction(self):
        study = side.report()
        self.assertEqual(json.loads(json.dumps(study)),m.read('project/posture-side.json'))
        self.assertEqual(len(study['cases']),182)
        self.assertTrue(all(r['balanced'] and r['share']>.15 for r in study['cases']))
        self.assertEqual(study['counts']['turned']['crossed'],204)
        self.assertEqual(study['counts']['smallest']['crossed'],221)
        self.assertTrue(all(v['standing']==13 for v in study['counts'].values()))

    def test_local_curvature(self):
        data = energy.report()
        self.assertEqual(data,m.read('project/posture-stiffness.json'))
        self.assertTrue(all(v['positive'] and v['pitchMin']>130 and v['difference']<.001 for v in data['rows']))
        source = m.read('project/posture-side.json')
        d = source['drawings'][0]
        case = source['cases'][0]
        row = pb.references()[0]
        q = np.array([*case['pl'][1:],case['lower'],case['upper']])
        cargo = V.scale(d[case['origin']],.001)
        value,grad,hess = energy.evaluate(row,cargo,q)
        # Independent mixed perturbation of all four coordinates.
        v = np.array([.4,-.1,.35,-.52])*1e-4
        both = sum(energy.evaluate(row,cargo,q+sign*v)[0] for sign in (-1,1))
        self.assertAlmostEqual(both-2*value,v@hess@v,places=8)
        with self.assertRaises(ValueError):
            energy.evaluate(row,cargo,q+[0.,-.1,0.,0.])
