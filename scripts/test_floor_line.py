"""Discrete elastic work, moment arms and interrupted virtual case regression."""
import unittest

import numpy as np

from scripts import floor_line as study

step = study.step


class Work(unittest.TestCase):
    def test_unilateral(self):
        def port(e,k):
            return dict(extension_m=max(e,0.),stiffness_n_per_m=k,damping_n_s_per_m=.2,
                        stored_energy_j=.5*k*max(e,0.)**2)
        for x,y in [(1,2),(2,1),(1,1),(-1,1),(1,-1),(0,0),(-1,-2),(1,.01)]:
            a,b = port(x,1000),port(y,750)
            t,d,f = step.law(a,b,y-x)
            self.assertGreaterEqual(min(t,d),0)
            self.assertAlmostEqual(b['stored_energy_j']-a['stored_energy_j'],t*(y-x)-d+f)
            if max(x,y)<=0 or (x,y)==(1,.01):
                self.assertEqual(t,0)
        zero = dict(port(1,1000),damping_n_s_per_m=0)
        end = dict(port(2,1000),damping_n_s_per_m=0)
        self.assertEqual(step.law(zero,end,1),(1500,0,0))

    def test_moment(self):
        eye = (.17,.33,-.4)
        anchor = (.5,3.,.9)
        def line(q):
            arm = step.floor.V.rotate(step.floor.path.quaternion(q[2]),eye)
            start = step.floor.V.add((0.,*q[:2]),arm)
            return dict(attachment=anchor,fairlead=start,chord=step.floor.V.norm(step.floor.V.sub(anchor,start)))
        q = np.array([1.,.1,-.32,0.])
        for angle in [0.,.001,-.3,1.]:
            end = q+np.array([.05,-.03,angle,.03])
            a,b = line(q),line(end)
            gradient = step.gradient(a,b,eye,q,end)
            self.assertAlmostEqual(gradient[[1,2,3]]@(end-q)[:3],a['chord']-b['chord'],places=13)
        with self.assertRaises(ValueError):
            step.gradient(a,dict(b,attachment=(0.,0.,0.)),eye,q,end)

    def test_reject_wrong_control(self):
        row = study.restart.reference()
        original = dict(traceHash=row['traceHash'],stop=row['stop'],peak=row['audit']['peak'])
        err = np.linspace(0.,.0001,553)
        record = dict(errors=err.tolist())
        study.verify(original,err,record)
        with self.assertRaises(ValueError):
            study.verify(dict(original,traceHash='bad'),err,record)
        with self.assertRaises(ValueError):
            study.verify(original,err+.00001,record)
        with self.assertRaises(ValueError):
            study.verify(original,err[:-1],dict(errors=err[:-1].tolist()))


class Comparison(unittest.TestCase):
    def test_matched_case(self):
        data = study.restart.read(study.OUTPUT)
        self.assertEqual(data['sources'],study.sources())
        self.assertEqual(data['plan'],study.PLAN)
        self.assertEqual(data['eventS'],20)
        self.assertEqual(data['matchedErrors'],553)
        self.assertLess(data['maxRestartDifferenceJ'],1e-8)
        self.assertIsNone(data['gridAgreement'])
        self.assertIsNone(data['hardwareVerified'])
        a,b = data['original'],data['trial']
        self.assertEqual(a['traceHash'],study.restart.reference()['traceHash'])
        self.assertNotEqual(a['traceHash'],b['traceHash'])
        self.assertEqual(a['atEvent'],b['atEvent'])
        self.assertEqual(a['maxAppliedDifferenceN'],0)
        self.assertGreater(b['maxAppliedDifferenceN'],60)
        self.assertLess(b['maxCableMismatchJ'],1e-10)
        self.assertTrue(1<b['maxIterations']<=20)
        self.assertLess(abs(b['peak']['errorJ']),abs(a['peak']['errorJ']))
        self.assertLess(abs(b['end']['errorJ']),data['bodyLimitJ'])
        self.assertLess(b['firstExcess']['afterS'],b['contact']['afterS'])
        self.assertEqual(b['peak'],b['contact'])
        self.assertEqual(data['bodyLimitJ'],.003)
        for row in (a,b):
            self.assertFalse(row['intervalWithinBound'])
            self.assertGreater(abs(row['peak']['errorJ']),data['bodyLimitJ'])
            self.assertEqual(row['stop'],'traction or line force')
            self.assertLess(row['maxCapacityNm'],study.PLAN['capNm'])
            self.assertLess(row['maxRotorErrorJ'],1e-9)
            self.assertLess(row['maxAccelError'],1e-7)
            self.assertGreater(row['minAppliedN'],row['tractionFloorN'])
            end = row['end']
            self.assertEqual(end['pullN'],0.)
            self.assertAlmostEqual(end['afterS'],.138)
            self.assertAlmostEqual(row['windowS'],.01125)
            self.assertGreater(end['payoutMps'],end['radialMps'])
            self.assertGreater(end['extensionMm'],.1)
            self.assertLess(end['elasticN']+end['dampingN'],0)
            for point in ('atEvent','contact','end','firstExcess','peak'):
                p = row[point]
                self.assertAlmostEqual(max(0.,p['elasticN']+p['dampingN']),p['pullN'],places=6)
