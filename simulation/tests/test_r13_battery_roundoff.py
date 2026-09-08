from dataclasses import replace
import json
import math
import unittest
import numpy as np
from simulation.src.odm_sim import r13_switched_material as m
from simulation.tests.test_r13_support_boundary import fixture


class BatteryRoundoffTests(unittest.TestCase):
    def test_small_signed_updates_match_independent_fsum(self):
        rng=np.random.default_rng(13303)
        for updates in ([1e-15]*10000,[-1e-15]*10000,rng.normal(size=10000)*1e-14):
            value=50.; correction=0.
            for increment in updates: value,correction=m.base.compensated_increment(value,float(increment),correction)
            self.assertEqual(value,math.fsum([50.,*updates]))
            self.assertLessEqual(abs(correction),math.ulp(value))

    def test_roundoff_is_restart_state_not_heat_credit(self):
        model,state=fixture(); model=replace(model,compensate_battery_updates=True)
        controls=m.topology.Controls(duty=.1)
        for _ in range(8): state=m.step(model,state,.5e-6,controls)
        self.assertNotEqual(state.ocv_roundoff,0.)
        self.assertEqual(m.accounted(model,state),m.accounted(model,replace(state,ocv_roundoff=0.)))
        snapshot=json.loads(json.dumps(m.snapshot(model,state)))
        restored=m.restore(model,snapshot); self.assertEqual(restored,state)
        self.assertEqual(m.step(model,restored,.5e-6,controls),m.step(model,state,.5e-6,controls))
        with self.assertRaises(m.EnergyError): m.restore(replace(model,compensate_battery_updates=False),snapshot)
        with self.assertRaises(m.EnergyError): m.validate(replace(model,compensate_battery_updates=False),state)

    def test_invalid_numeric_state_and_option(self):
        model,state=fixture()
        with self.assertRaises(m.EnergyError): replace(model,compensate_battery_updates=1)
        for correction in (1e-6,float('nan'),float('inf')):
            with self.assertRaises(m.EnergyError): m.validate(replace(model,compensate_battery_updates=True),replace(state,ocv_roundoff=correction))


if __name__=='__main__': unittest.main()
