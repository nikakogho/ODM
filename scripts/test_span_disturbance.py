"""Independent controls for the imposed moment and its motion receipts."""
from dataclasses import dataclass
import json
import math
import unittest
from unittest.mock import patch

from scripts import span_disturbance as model


@dataclass
class Evaluation:
    external_moment_n_m: tuple = (1.,2.,3.)
    external_power_w: float = 4.
    wall: float = 5.


class MomentControls(unittest.TestCase):
    def test_wave_and_impulse(self):
        self.assertEqual(model.wave(1.5),0.)
        self.assertEqual(model.wave(1.6-1),0.)
        self.assertAlmostEqual(model.wave(2.),.5)
        self.assertEqual(model.wave(2.5),1.)
        self.assertEqual(model.wave(20.),1.)
        for dt in (.0005,.00025):
            area = math.fsum(model.wave(i*dt)*dt for i in range(round(3/dt)+1))
            self.assertAlmostEqual(area-dt/2,1.,delta=1e-9)

    def test_external_ledger(self):
        e = model.account(Evaluation(),(-3.,0.,0.),(2.,4.,6.))
        self.assertEqual(e.external_moment_n_m,(-2.,2.,3.))
        self.assertEqual(e.external_power_w,-2.)
        self.assertEqual(e.wall,5.)

    def test_derivative_routes_only_to_lower_torque(self):
        w = object.__new__(model.Disturbed)
        w.derivatives = 0
        w.field = (7.,0.,0.)
        with patch.object(model,'DERIVATIVE',side_effect=lambda **k:k):
            result = w.derivative(lower_torque_n_m=(1.,2.,3.),upper_torque_n_m=(4.,5.,6.))
        self.assertEqual(result,dict(lower_torque_n_m=(8.,2.,3.),upper_torque_n_m=(4.,5.,6.)))
        self.assertEqual(w.derivatives,1)

    def test_stage_clock_and_no_double_counting(self):
        w = object.__new__(model.Disturbed)
        w.dt = .0005
        w.index = 6000
        w.calls = w.derivatives = w.index*5
        w.amplitude = -3.
        w.initial_time = w.work = w.impulse = w.peak = w.max_clock_error = 0.
        def unforced(*args):
            w.derivatives += 1
            return Evaluation()
        w.unforced = unforced
        state = type('State',(),dict(time_s=3.))
        values = (0.,)*10+(2.,4.,6.)
        for fraction in (0,0,.5,.5,1):
            e = w.evaluate(None,state,values,None,fraction*w.dt)
            self.assertEqual(e.external_power_w,-2.)
        self.assertAlmostEqual(w.work,-6*w.dt)
        self.assertAlmostEqual(w.impulse,-3*w.dt)
        with self.assertRaises(ValueError):
            w.evaluate(None,state,values,None)

    def test_serialized_vectors(self):
        a = [(1., 2., 3.)]
        b = json.loads(json.dumps(a))
        self.assertNotEqual(a,b)
        self.assertEqual(model.DIGEST(a),model.DIGEST(b))
        b[0][2] += 1e-12
        self.assertNotEqual(model.DIGEST(a),model.DIGEST(b))


class Verification(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = json.loads((model.STUDY/'summary.json').read_bytes())
        cls.data = json.loads((model.STUDY/'verified.json').read_bytes())
        cls.records = cls.data['rows']
        cls.hashes,_,_,cls.references = model.sources()

    def test_same_inputs_same_frames(self):
        self.assertEqual(self.hashes,self.data['hashes'])
        self.assertTrue(self.data['sources_unchanged'])
        # Six cases failed the strict frame count check. Keep the negative receipt.
        self.assertFalse(self.data['verified'])
        self.assertEqual([[r['kg'],r['sign'],r['dt_s']] for r in self.records],
                         model.PLAN['cases_kg_sign_dt_s'])
        for r,first in zip(self.records,self.first['rows'],strict=True):
            old = self.references[r['kg'],r['dt_s']]
            for k in ('kg','sign','dt_s','input_hash','initialization_hash','trajectory_hash',
                      'frames_hash','summary','energy','transitions'):
                self.assertEqual(r[k],first[k])
            for k in ('geometry','common_prefix'):
                self.assertFalse(first['checks'][k])
                self.assertTrue(r['checks'][k])
            for k in ('control','exposure','repeat','matched_start'):
                self.assertTrue(r['checks'][k])
            self.assertEqual(r['prefix']['count'],76)
            self.assertEqual(r['prefix']['nominal'],r['prefix']['observed'])
            self.assertEqual(r['geometry']['observed'],model.DIGEST(old['summary']['row_audit']['local_tips_m']))
            self.assertEqual(r['geometry']['observed'],r['geometry']['nominal'])
            if r['sign']==0:
                for k in ('trajectory_hash','frames_hash'):
                    self.assertEqual(r[k],old[k])
            for k,v in model.nominal.assess(r,old).items():
                self.assertEqual(r['checks'][k],v)

    def test_moment_and_saved_loads(self):
        for r in self.records:
            s = r['summary']
            a = s['moment_audit']
            amplitude = r['kg']*r['sign']*9.80665*.025
            self.assertAlmostEqual(a['amplitude_Nm'],amplitude)
            self.assertAlmostEqual(a['impulse_Nms'],amplitude*(s['elapsed_time_s']-2.),delta=1e-7)
            self.assertEqual(a['derivatives'],5*round(s['elapsed_time_s']/r['dt_s'])+1)
            self.assertEqual(a['derivatives'],a['evaluations'])
            self.assertEqual(a['evaluations'],s['row_audit']['evaluations'])
            samples = r['reactions']['time_and_forces_s_N_N']
            self.assertLess(r['reactions']['max_delay_s'],1e-8)
            self.assertLess(r['reactions']['max_error_N'],1e-8)
            self.assertTrue(all(i[0]<j[0] for i,j in zip(samples,samples[1:])))
            for t,low,high in samples:
                self.assertGreaterEqual(min(low,high),0.)
                self.assertGreaterEqual(min(low,high)+1e-6,s['row_audit']['minimum_share']*(low+high))
            self.assertEqual(any(low+high==0 for _,low,high in samples),s['wall_support_lost_during_ascent'])

    def test_fault_and_numerical_results_are_distinct(self):
        for r in self.records:
            high_demand = r['kg']>=110 and r['sign']==1
            self.assertEqual(r['summary']['fault_code'],'BODY_TILT_LIMIT' if high_demand else 'NONE')
            self.assertEqual(r['checks']['reconstruction'],r['sign']==0 or r['kg']==90)
            self.assertEqual(all(r['checks'].values()),r['sign']==0 or r['kg']==90)
            self.assertEqual(r['checks']['mission'],not high_demand)
            self.assertEqual(r['checks']['both_loaded'],not high_demand)
            self.assertEqual(r['passed_numerical_gates'],not high_demand or r['dt_s']==.00025)
            for k,v in r['numerical_gates'].items():
                self.assertEqual(v,0<=r['energy'][k]<=model.nominal.LIMITS[k])
        for p in self.data['comparisons']:
            a,b = [r for r in self.records if (r['kg'],r['sign'])==(p['kg'],p['sign'])]
            for k,v in model.nominal.baseline.pair(a,b).items():
                self.assertEqual(p[k],v)
            self.assertTrue(p['matched_checks'] and p['checks']['same_outcome'])
            self.assertEqual(p['agreement'],p['sign']==-1)
