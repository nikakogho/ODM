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
