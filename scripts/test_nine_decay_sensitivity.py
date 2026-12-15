"""Offline controls for the three frozen-payout damping assumptions."""
from itertools import product
from math import cos, fsum, sin
from types import FunctionType
import unittest

import numpy as np

from scripts import nine_decay_sensitivity as study
from scripts import test_nine_hold_decay as checks


SCALES = (0.,.5,1.)
MOMENTS = (0.,65.8,-65.8)


class Joint(unittest.TestCase):
    def test_cloned_damping_and_unscaled_soft_limit(self):
        law = study.baseline.laws
        original = law.joint
        # Nontrivial world axes avoid silently applying the local diagonal
        # directly to world rates. The spring deflection is about local x.
        L = np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
        w = np.array([.4,-.3,.1])
        rate = np.array([-.3,.5,.7])
        for scale in SCALES:
            run = study.response(scale)
            rhs = run.__globals__['rhs']
            self.assertIs(run.__globals__['integrate'].py_func.__globals__['rhs'],rhs)
            clone = rhs.py_func.__globals__['laws'].joint.py_func
            # Use the cloned coefficients but avoid compiling even the dot
            # helper. No derivative loop or trajectory integration is needed.
            joint = FunctionType(clone.__code__,dict(clone.__globals__,_dot=law._dot.py_func))
            for angle in (0.,.15,-.41):
                c,s = cos(angle),sin(angle)
                U = L@np.array([[1.,0.,0.],[0.,c,-s],[0.,s,c]])
                torque,energy,loss,margin = joint(L,U,w,w+L@rate)
                excess = max(0.,abs(angle)-law.LIMIT[0])
                damping = np.array([60.,60.,90.])*scale
                if excess:
                    damping[0] += 120.
                elastic = np.array([300.*angle+2500.*np.sign(angle)*excess,0.,0.])
                np.testing.assert_allclose(torque,-L@(elastic+damping*rate),rtol=0,atol=1e-10)
                self.assertAlmostEqual(energy,.5*(300.*angle**2+2500.*excess**2),places=10)
                self.assertAlmostEqual(loss,damping@(rate**2),places=10)
                self.assertAlmostEqual(margin,law.LIMIT[0]-abs(angle),places=10)
        self.assertIs(law.joint,original)
        self.assertEqual(original.py_func.__globals__['C'],(60.,60.,90.))


class Archive(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)
        cls.rows = cls.data['rows']
        cls.original = study.read('project/nine-hold-decay.json')
        cls.holds = {(r['kg'],r['dt']):r for r in study.read('project/nine-flex-hold.json')['rows']}
        cls.inputs = study.read('project/entry-inputs.json')['endpoints']

    def test_grid_and_nominal_reproduction(self):
        d = self.data
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['durationS'],12)
        self.assertEqual(d['nominal'],[60.,60.,90.])
        self.assertEqual(d['lossOrder'],['lines','wall','joint','drag'])
        for k in ('physicalFit','stability','fullReturn'):
            self.assertIsNone(d[k])
        self.assertCountEqual([(r['scale'],r['kg'],r['dt']) for r in self.rows],
                              product(SCALES,(60,120),(.00025,.0005)))
        for row in self.rows:
            ref, = [r for r in self.original['rows'] if (r['kg'],r['dt'])==(row['kg'],row['dt'])]
            for field in ('shape','lineC','wallC','drag'):
                self.assertEqual(row[field],ref[field])
            self.assertCountEqual([c['momentKgMm'] for c in row['cases']],MOMENTS)
            for c in row['cases']:
                base, = [v for v in ref['cases'] if v['momentKgMm']==c['momentKgMm']]
                expected = {k:v for k,v in base.items() if k!='trace'}
                self.assertEqual(c.keys(),expected.keys())
                for field in ('disturbanceJ','initialSpeedMps','restAcceleration'):
                    self.assertEqual(c[field],base[field])
                if row['scale']==1:
                    self.assertEqual(c,expected)

    def test_energy_and_contact(self):
        laws = checks.flex.joint_law()
        for row in self.rows:
            dt = row['dt']
            hold = self.holds[row['kg'],dt]
            cable = self.inputs[str(row['kg'])]['cable']
            for c in row['cases']:
                pose, = [p for p in hold['cases'] if p['momentKgMm']==c['momentKgMm']]
                start,props = study.baseline.setup(hold,pose)
                final = np.array(c['finalState'])
                self.assertEqual(final.shape,(20,))
                self.assertTrue(np.all(np.isfinite(final)))
                for q in (final[3:7],final[7:11]):
                    self.assertAlmostEqual(q@q,1.,places=10)
                # The independent Newton-Euler control computes mechanical
                # energy and contact from a state. Neither uses joint damping.
                initial = checks.independent(start,props,cable,laws)[1]
                _,end,_,pull,wall = checks.independent(final,props,cable,laws)
                self.assertAlmostEqual(end-initial,c['remainingJ'],delta=1e-9)
                self.assertLessEqual(c['minPullN'],pull+1e-7)
                self.assertLessEqual(c['minWallN'],wall+1e-7)
                speed = -.01 if c['momentKgMm']<0 else .01
                kick = .5*hold['frozen']['totalKg']*speed**2
                self.assertAlmostEqual(kick,c['disturbanceJ'],places=12)
                self.assertEqual(c['initialSpeedMps'],speed)
                line,wall_loss,joint,drag = c['lossJ']
                self.assertGreater(min(line,wall_loss),0)
                self.assertEqual(drag,0.)
                if row['scale']==0:
                    self.assertEqual(joint,0.)
                else:
                    self.assertGreater(joint,0.)
                error = c['maxBalanceErrorJ']
                self.assertLess(error,1.e-6*kick)
                self.assertLessEqual(abs(c['remainingJ']+fsum(c['lossJ'])-kick),error+1e-10)
                self.assertTrue(0<c['remainingJ']<kick)
                self.assertIsNone(c['stop'])
                self.assertEqual(c['endS'],12)
                for k in ('minPullN','minWallN','wallSpareN','jointMarginRad','usageSpare'):
                    self.assertGreater(c[k],0.)
                for i,t,peak in zip(range(4),c['peakTimesS'],c['peakMm'],strict=True):
                    self.assertTrue(3*i<=t<=3*(i+1))
                    self.assertAlmostEqual(t/dt,round(t/dt))
                    self.assertGreater(peak,0.)

    def test_reflection(self):
        polar,axial = [-1,1,1],[1,-1,-1]
        transform = np.r_[polar,1,axial,1,axial,polar,axial,axial]
        for row in self.rows:
            by_moment = {v['momentKgMm']:v for v in row['cases']}
            a,b = by_moment[65.8],by_moment[-65.8]
            np.testing.assert_allclose(transform*a['finalState'],b['finalState'],atol=1e-8,rtol=0)
            np.testing.assert_allclose(a['lossJ'],b['lossJ'],atol=1e-9,rtol=0)


if __name__=='__main__':
    unittest.main()
