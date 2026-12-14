"""Offline checks for sole geometry, power, stop timing and controls."""
import unittest
import numpy as np
from scripts import floor_response as study

cases = study.cases


class ContactTests(unittest.TestCase):
    def test_one_foot_and_virtual_work(self):
        body = [1.,1.,0.,1.,0.,0.,0.,0.,-2.,0.,.5,0.,1.]
        feet = np.array([[[.1,-1.02,.3],[.1,-.98,.3]],[[-.1,-.99,.3],[-.1,-.84,.3]]])
        gap,f,arm,energy,power = cases.reaction(feet,np.float64(0.),10000,body)
        for v in (gap,f,*arm,energy,power):
            self.assertIs(type(v),float)
        self.assertAlmostEqual(gap,-.02)
        self.assertAlmostEqual(f,200)
        self.assertAlmostEqual(energy,2)
        np.testing.assert_allclose(arm,[.1,-1.,.3])
        self.assertAlmostEqual(power,f*(-2+.1-.5*.3))
        moved = body.copy()
        moved[1] += .03
        self.assertEqual(cases.reaction(feet,0.,10000,moved)[1:],(0.,(0.,0.,0.),0.,0.))
        self.assertEqual(cases.reaction(feet,0.,0,body)[1],0.)

    def test_rotated_pair(self):
        # A quarter turn maps local +X to world +Y.
        q = .5**.5
        body = [0.,1.,0.,q,0.,0.,q,0.,1.,0.,0.,0.,0.]
        feet = np.array([[[-1.1,-.2,.3],[-.7,-.2,.3]],[[-1.3,.2,.1],[-.4,.2,.1]]])
        gap,f,arm,energy,power = cases.reaction(feet,0.,10,body)
        np.testing.assert_allclose([gap,f,*arm,energy,power],[-.3,4.,-.1,-1.,.15,.5,4.])

    def test_previous_evaluation(self):
        t = np.arange(21)*.0005
        force = np.zeros_like(t)
        force[8:10] = 1.
        force[10:] = 3.
        stage = force.copy()
        stage[7] = .2
        bracket,first,stop = study.contact_times(t,force,stage,.0005,1.)
        self.assertEqual(bracket,[t[7],t[8]])
        self.assertEqual((first,stop),(7,20))
        zero = np.zeros_like(t)
        self.assertEqual(study.contact_times(t,zero,zero,.0005,1.),(None,None,None))

    def test_saved(self):
        d = study.READ(study.OUTPUT)
        self.assertEqual(d['sources'],study.sources())
        self.assertEqual(d['plan'],cases.PLAN)
        prior = study.READ(study.trip.OUTPUT)['rows']
        self.assertEqual(len(d['rows']),20)
        for kg in [60,120]:
            for dt in [.0005,.00025]:
                ref, = [r for r in prior if (r['kg'],r['dt'])==(kg,dt)]
                runs = [r for r in d['rows'] if (r['kg'],r['dt'])==(kg,dt)]
                self.assertEqual({(r['pose'],r['k']) for r in runs},
                                 {('stand',0),('stand',10000),('stand',50000),
                                  ('left-step',10000),('left-step',50000)})
                self.assertEqual(len({r['planeM'] for r in runs}),1)
                for r in runs:
                    self.assertTrue(r['energyPass'])
                    self.assertGreater(r['minWallPointN'],0)
                    self.assertEqual(r['wallLosses'],0)
                    self.assertGreater(r['comparedTicks']*dt,17)
                    if r['pose']=='stand' and r['k']:
                        self.assertFalse(r['held'])
                        self.assertEqual(r['fault'],'UNDECLARED_GROUND_CONTACT')
                        self.assertEqual(r['endS'],r['faultS'])
                        self.assertGreater(r['priorN'],1)
                        self.assertLess(r['firstContactS'][1],r['faultS'])
                        self.assertLess(r['workJ'],0)
                        self.assertLess(abs(r['workJ']+r['storedJ']),1e-6)
                        self.assertLess(r['maxSpringResidualJ'],1e-6)
                        self.assertGreaterEqual(r['lastStepPeakN'],r['lastN'])
                    else:
                        self.assertTrue(r['held'])
                        self.assertEqual(r['fault'],'NONE')
                        self.assertEqual(r['peakStateN'],0)
                        self.assertEqual(r['framesHash'],ref['framesHash'])
                        self.assertEqual(r['sensorsHash'],ref['sensorsHash'])
                        self.assertEqual(r['minGapMm']>0,r['pose']=='left-step')
