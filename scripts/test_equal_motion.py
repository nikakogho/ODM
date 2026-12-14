"""Checks of the ideal travel constraint, archived replays and cost scope."""
import unittest
from itertools import product

import numpy as np

from scripts import equal_motion as study


class Equations(unittest.TestCase):
    def test_combined_inertia(self):
        # Independent summed torque balance including different side loads,
        # velocity reversal, opposing motion and stationary friction.
        step = study.cases.drive.e.gearbox_step
        for speed,torque,brake in product((-.1,0.,.1),(-2.,0.,2.),(0.,5.,100.)):
            def solve(multiplier,load):
                return step(.33*multiplier,speed,torque*multiplier,16.,.92,.85,
                            load,brake*multiplier,.01,.1*multiplier)
            left,right = 12.,27.
            axis = solve(1,(left+right)/2)
            combined = solve(2,left+right)
            for field in ('omega_rad_per_s','angle_rad','mean_omega_rad_per_s'):
                self.assertAlmostEqual(axis[field],combined[field])
            for field in ('drive_work_j','load_work_j','brake_work_j','kinetic_change_j','motor_work_j'):
                self.assertAlmostEqual(axis[field]*2,combined[field])
            self.assertAlmostEqual(combined['load_work_j'],left*axis['angle_rad']+right*axis['angle_rad'])

    def test_slack(self):
        law = dict(ea_n=1e6,termination_stiffness_n_per_m=1e6,
                   damping_n_s_per_m=0.,termination_damping_n_s_per_m=0.)
        forces = study.tensions([1,1],[.99,1.002],[0.,0.],[0.,0.],law)
        np.testing.assert_allclose(forces,[0.,1000.])


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = study.READ(study.OUTPUT)
        cls.rows = {(r['kg'],r['sign'],r['dt']):r for r in cls.data['rows']}

    def test_sources(self):
        self.assertEqual(self.data['sources'],study.sources())
        self.assertEqual(self.data['plan'],study.cases.PLAN)
        self.assertEqual(len(self.data['rows']),12)
        self.assertEqual(set(self.rows),set(product((60,120),(-1,0,1),(.0005,.00025))))
        for old in study.READ(study.prior.OUTPUT)['rows']:
            row = self.rows[old['kg'],old['sign'],old['dt']]
            self.assertEqual(old['framesHash'],row['sourceHash'])
            self.assertEqual(old['inputHash'],row['result']['inputHash'])
            self.assertEqual(old['startHash'],row['result']['startHash'])
            self.assertAlmostEqual(old['appliedImpulseNms'],row['result']['appliedImpulseNms'])

    def test_continuous(self):
        for r in self.rows.values():
            c,x = r['coupled'],r['result']
            self.assertTrue(r['passed'] and x['passed'] and x['energyPass'])
            self.assertEqual(x['fault'],'NONE')
            self.assertEqual(x['maxSentGapA'],0)
            self.assertEqual(c['calls'],2*round(x['endS']/r['dt']))
            self.assertEqual(c['maxSpeedMismatch'],0)
            self.assertEqual(c['maxAngleMismatch'],0)
            self.assertLess(c['totalAbsNetWorkJ'],1e-10)
            self.assertLess(c['maxTravelMismatchM'],1e-12)
            self.assertGreater(min(r['points']['minimumN']),0)
            self.assertEqual(r['points']['missingAny'],0)
            self.assertLess(r['after']['peakGapMm'],1e-7)
            self.assertLess(r['before']['maxForceErrorN'],1e-7)
            self.assertLess(r['after']['maxForceErrorN'],1e-7)
            self.assertEqual(r['after']['frozenEither'],0)
        self.assertEqual(len(self.data['pairs']),6)
        self.assertTrue(all(p['passed'] and p['comparison']['agreement'] for p in self.data['pairs']))

    def test_tradeoff(self):
        for (kg,sign,dt),r in self.rows.items():
            x,y = r['before'],r['after']
            if sign==0:
                self.assertLess(x['peakGapMm'],1e-6)
                self.assertLess(r['poseChange']['peakCentreMm'],1e-5)
                self.assertEqual(x['frozenEither'],0)
                continue
            self.assertAlmostEqual(x['gapAtS'],3.02 if kg==60 else 2.8)
            self.assertAlmostEqual(x['peakGapMm'],24.1 if kg==60 else 31.55,delta=.01)
            self.assertAlmostEqual(x['peakGapMm'],self.rows[kg,-sign,dt]['before']['peakGapMm'],places=6)
            self.assertEqual(2*x['equalErrorMm'],x['peakGapMm'])
            self.assertEqual(x['frozenAtGapN'][0],0)
            self.assertGreater(x['frozenAtGapN'][1],self.data['modelLimitN'])
            self.assertGreater(y['tensionGapN'],x['tensionGapN'])
            self.assertLess(r['result']['peakRad'],.11*r['oldTilt'])
            self.assertGreater(r['poseChange']['peakCentreMm'],22)
            self.assertAlmostEqual(y['tensionAtS'],1.98)

    def test_cost(self):
        p = self.data['price']
        self.assertEqual(p,study.cost())
        self.assertAlmostEqual(p['paidUsd']+p['reducedNewUsd'],p['reducedPartialUsd'])
        self.assertAlmostEqual(p['originalUsd']-p['gearUsd'],p['reducedPartialUsd'])
        self.assertEqual(p['overUsd'],171.32)
        for key in ('actualSavingsUsd','installedKg','completeUsd'):
            self.assertIsNone(p[key])


if __name__=='__main__':
    unittest.main()
