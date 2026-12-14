"""Rigid contact and replay checks for the initial acceleration comparison."""
import unittest

import numpy as np

from scripts import response_study as study

kernel = study.kernel


class FloorResponse(unittest.TestCase):
    def test_one_edge(self):
        def solve(y,z):
            ans = kernel.reactions(np.array([y,z,0.,0.]),np.eye(4)[:,:2],
                                   np.eye(4)[:1],np.eye(4)[1],.3)
            self.assertEqual(len(ans),1)
            return ans[0]
        for sign in (-1,1):
            a = solve(-10,sign*4)
            self.assertEqual(a['mode'],'slide')
            np.testing.assert_allclose(a['forces'],[10,-sign*3])
            self.assertAlmostEqual(a['footAccel'],sign)
            self.assertEqual(solve(-10,sign*3)['mode'],'stick')
        self.assertEqual(solve(1,4)['mode'],'free')
        self.assertEqual(solve(0,0)['mode'],'free')

    def test_two_edges(self):
        normal = np.array([[1.,0.,1.,0.],[1.,0.,-1.,0.]])
        tangent = np.eye(4)[1]
        matrix = np.vstack((normal,tangent)).T
        for pitch,forces in ((0,[5,5,-2]),(12,[0,11,-2]),(-12,[11,0,-2])):
            a, = kernel.reactions(np.array([-10.,2.,pitch,0.]),matrix,normal,tangent,.3)
            np.testing.assert_allclose(a['forces'],forces)
            self.assertEqual(a['mode'],'stick')
            self.assertTrue((a['normalAccel']>=0).all())

    def test_multiple_and_missing_are_visible(self):
        # Artificial coupling, solely to exercise non-unique and infeasible inputs.
        normal = np.eye(4)[:1]
        tangent = np.eye(4)[1]
        matrix = np.array([[1.,5.],[5.,26.],[0.,0.],[0.,0.]])
        solutions = kernel.reactions(np.array([1.,10.,0.,0.]),matrix,normal,tangent,.3)
        self.assertGreater(len(solutions),1)
        self.assertFalse(kernel.reactions(np.array([-1.,0.,0.,0.]),matrix*0,normal,tangent,.3))


class FootResponse(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.read(study.OUTPUT)

    def test_grid(self):
        self.assertEqual(self.data['sources'],study.sources())
        rows = self.data['cases']
        expected = {(kg,p,mu) for kg in (60,90,120) for p in ('short','middle','tall') for mu in (.1,.3,.6)}
        self.assertEqual(len(rows),len(expected))
        self.assertEqual({(r['kg'],r['profile'],r['mu']) for r in rows},expected)
        for r in rows:
            self.assertEqual(r['earlier']['paidMm']==r['release']['paidMm'],r['mu']!=.1)
            self.assertGreater(r['earlier']['floorN'],0)
            self.assertAlmostEqual(r['release']['floorN'],0)
            for k in ('earlier','release'):
                self.assertLess(r[k]['residual'],kernel.TOL)
                self.assertEqual([(t['axis'],t['delta']) for t in r[k]['trials']],
                                 [(a,d) for a,d,i in study.probes(k=='release')])

    def test_shifted_stances(self):
        for r in self.data['cases']:
            if r['mu']==.1:
                self.assertNotIn('nearby',r)
                continue
            near = r['nearby']
            self.assertEqual([v['shiftMm'] for v in near],[s*x for x in study.SIZES for s in (-1,1)])
            for v in near:
                self.assertEqual(v['status'],'balanced')
                self.assertGreater(v['marginN'],0)
                self.assertLess(v['residual'],kernel.TOL)
                self.assertLess((v['floorN']-r['earlier']['floorN'])*v['shiftMm'],0)

    def test_initial_sign_and_cone(self):
        unclear = 0
        for r in self.data['cases']:
            for k in ('earlier','release'):
                for t in r[k]['trials']:
                    a, = t['choices']
                    self.assertLessEqual(abs(a['frictionN']),r['mu']*a['floorN']+1e-7)
                    self.assertTrue(all(x>=-1e-7 for x in a['vertical']))
                    if a['mode']=='stick':
                        self.assertLess(abs(a['slipAccel']),1e-7)
                    if a['mode']=='slide':
                        self.assertLess(a['slipAccel']*a['frictionN'],0)
                    if k=='earlier' and r['mu']>.1:
                        self.assertEqual(a['mode'],'stick')
                    if k=='release' and t['axis']=='z':
                        self.assertEqual(a['mode']=='free',t['delta']<0)
                        if t['delta']<0:
                            self.assertGreater(min(a['vertical']),1e-7)
                    if a['direction']=='unclear':
                        unclear += 1
                        self.assertEqual((r['mu'],k,r[k]['edges'],t['axis']),(.1,'earlier',2,'z'))
                        self.assertGreater(t['delta'],0)
                    else:
                        self.assertLess(a['accel']*t['delta'],0)
                        self.assertEqual(a['direction'],'back')
        self.assertEqual(unclear,18)
