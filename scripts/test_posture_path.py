"""Offline checks of signed moments, geometric continuity and sensitivity."""
import unittest

import numpy as np

from scripts import foot_offset as study

fixed,path = study.fixed,study.path


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.free,cls.pinned,cls.offset = [path.read(x.OUTPUT) for x in (path,fixed,study)]

    def test_sources(self):
        for mod,data in zip((path,fixed,study),(self.free,self.pinned,self.offset),strict=True):
            self.assertEqual(mod.sources(),data['sources'])
            self.assertEqual({(v['kg'],v['profile']) for v in data['cases']},
                             {(kg,k) for kg in (60,90,120) for k in ('short','middle','tall')})

    def test_sagittal_balance(self):
        for r in self.free['cases']:
            m = path.pitch.Model(**r['model'])
            targets = fixed.positions(m)
            for i in (0,1,50,100,175,195,199,200):
                f = i/200
                for q in (m.balance(f),fixed.balance(m,f,targets)):
                    self.assertLess(abs(q['pitch']),1e-7)
                    self.assertAlmostEqual(q['normal']+q.get('horizontal',0),sum(q['rows']))
                    torque = m.spring*(q['upper']-q['lower'])
                    self.assertAlmostEqual(torque,m.upperMass*m.gravity*m.upper[0]*np.sin(q['upper']))
                    # Recompute the signed pitch around the lower mass centre.
                    y,z = path.pitch.turn(m.eye,q['lower'])
                    moment = m.weight*q['centre']+y*q['normal']-z*f*m.weight
                    moment -= sum(path.pitch.turn(v,q['lower'])[0]*n for v,n in zip(m.tips,q['rows']))
                    moment -= q['y']*q.get('horizontal',0)+q['contact']*q['ground']
                    self.assertAlmostEqual(moment,0.,places=6)
                    ends = [path.pitch.turn(v,q['lower']-m.flat) for v in m.sole]
                    self.assertAlmostEqual(q['tipY']+min(v[0] for v in ends),0.)

    def test_kernel_and_refinement(self):
        for a,b,c in zip(self.free['cases'],self.pinned['cases'],self.offset['cases'],strict=True):
            for r in (a,b):
                self.assertLess(max(r['maxLinear'],r['maxAngular']),1e-7)
                self.assertLess(r['peakWallUse'],1.)
            self.assertGreaterEqual(c['minimumShare'],.10)
            self.assertLess(c['freeStepDeg'],a['summary']['maxStepDeg'])
            self.assertLess(c['fixedStepDeg'],b['maxStepDeg'])
            self.assertTrue(.25<c['freeFirstShare']<.45)
            self.assertTrue(9.4<max(a['summary']['travelMm'])<12.)
            self.assertEqual([r['zeroAtRelease'] for r in c['offsets']],[False,True,False])
            for r in c['offsets']:
                self.assertIsNone(r['near'][-1]['ratio'])
                self.assertEqual(r['near'][-1]['verticalN'],0.)
                if r['offsetMm']:
                    self.assertGreater(r['near'][-1]['horizontalN']*r['offsetMm'],1.39)
                    self.assertGreater(r['near'][-2]['ratio'],90.)
                else:
                    self.assertLess(r['near'][-2]['ratio'],.1)


if __name__=='__main__':
    unittest.main()
