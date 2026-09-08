from dataclasses import replace
import json
import math
from pathlib import Path
import unittest
import numpy as np
from simulation.src.odm_sim import r13_switched_material as m
from simulation.tests.test_r13_switched_material import fixture


def compiled_fixture():
    model,state=fixture()
    return replace(model,material=replace(model.material,numerical_backend='compiled')),state


class MaterialThermalTests(unittest.TestCase):
    def test_resistance_reference_is_independent_of_ambient(self):
        model,state=compiled_fixture()
        model=replace(model,motor_resistance_temperature_coefficient=.004,motor_resistance_reference_temperature=20.)
        state=replace(state,motor_temperature=80.)
        warm=replace(model,gear=replace(model.gear,ambient=40.))
        a=m.evaluate(model,state); b=m.evaluate(warm,state)
        self.assertEqual(a['winding_resistance'],b['winding_resistance'])
        self.assertAlmostEqual(a['winding_resistance'],.15*(1+.004*60.))
        self.assertNotEqual(a['thermal_rates'][2],b['thermal_rates'][2])
        for value in (-273.15,float('nan'),float('inf')):
            with self.assertRaises(m.EnergyError): replace(model,motor_resistance_reference_temperature=value)

    def test_disabled_feedback_matches_frozen_prechange_trace_exactly(self):
        baseline=json.loads((Path(__file__).resolve().parents[1]/'scenarios/r13_thermal_off_baseline.json').read_text(encoding='utf-8'))
        model,state=compiled_fixture(); controls=m.topology.Controls(**baseline['controls'])
        for i,row in enumerate(baseline['rows']):
            # Remove only the subsequently added, separately asserted zero
            # boundary ledger before comparing every pre-thermal coordinate.
            index=len(m.base.mechanical.packed(state))-1
            self.assertEqual(state.boundary_heat,0.)
            np.testing.assert_array_equal(np.delete(m.base.packed(state),index)[:-4],row['packed'])
            if i<len(baseline['rows'])-1: state=m.step(model,state,1e-6,controls)

    def test_temperature_feedback_power_and_signed_heat_partition(self):
        model,state=compiled_fixture(); model=replace(model,motor_resistance_temperature_coefficient=.004)
        for motor,gear in ((100.,60.),(10.,15.),(25.,25.)):
            start=replace(state,motor_temperature=motor,gear_temperature=gear)
            row=m.evaluate(model,start,m.topology.Controls(duty=.1))
            self.assertAlmostEqual(row['winding_resistance'],.15*(1+.004*(motor-25.)))
            rates=row['thermal_rates']
            self.assertAlmostEqual(model.gear.motor_capacity*rates[0]+rates[2],row['electrical_rates'][3])
            self.assertAlmostEqual(model.gear.gear_capacity*rates[1]+rates[3],row['gear_heat_power'])
            balance=row['energy_rate']+row['friction_power_loss']+row['joint_heat_power']+row['gear_heat_power']+row['electrical_heat_power']-row['external_power']-row['constraint_power']-row['static_power']
            self.assertLess(abs(balance),1e-8)
            if motor<25.: self.assertLess(rates[2],0.)

    def test_evolving_partition_refinement_and_exact_restart(self):
        model,start=compiled_fixture(); model=replace(model,motor_resistance_temperature_coefficient=.004)
        start=replace(start,motor_temperature=80.,gear_temperature=50.)
        controls=m.topology.Controls(duty=.1); initial=m.base.thermal_partition(model,start); energy=m.accounted(model,start)
        a=start; b=start
        for _ in range(4): a=m.step(model,a,1e-6,controls)
        for _ in range(8): b=m.step(model,b,.5e-6,controls)
        np.testing.assert_allclose(m.base.thermal_partition(model,b),initial,rtol=0,atol=1e-8)
        np.testing.assert_allclose(m.base.packed(a),m.base.packed(b),rtol=0,atol=1e-9)
        self.assertLess(abs(m.accounted(model,b)-energy),1e-8)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,b))))
        self.assertEqual(restored,b)
        self.assertEqual(m.step(model,b,1e-6,controls),m.step(model,restored,1e-6,controls))

    def test_cooling_limit_matches_exponential_and_zero_conductance(self):
        model,state=compiled_fixture()
        links=tuple(replace(x,static_capacity=0.,kinetic_capacity=0.) for x in model.dry_links)
        model=replace(model,dry_links=links)
        state=replace(state,rotor_angles=(0.,0.,0.),rotor_speeds=(0.,0.,0.),electrical=replace(state.electrical,current=0.),motor_temperature=50.,gear_temperature=50.)
        result=m.step(model,state,1e-6,m.topology.Controls(motor_isolated=True))
        self.assertAlmostEqual(result.motor_temperature,25.+25.*math.exp(-model.gear.motor_conductance/model.gear.motor_capacity*1e-6),places=10)
        model=replace(model,gear=replace(model.gear,motor_conductance=0.,gear_conductance=0.))
        row=m.evaluate(model,state)
        self.assertEqual(tuple(row['thermal_rates'][2:]),(0.,0.))

    def test_invalid_temperature_resistance_and_unresolved_thermal_time(self):
        model,state=compiled_fixture()
        with self.assertRaises(m.EnergyError): m.validate(model,replace(state,motor_temperature=-300.))
        with self.assertRaises(m.EnergyError): replace(model,motor_resistance_temperature_coefficient=-.001)
        with self.assertRaises(m.EnergyError): m.validate(replace(model,motor_resistance_temperature_coefficient=1.),replace(state,motor_temperature=0.))
        tiny=replace(model,gear=replace(model.gear,motor_capacity=1e-8))
        with self.assertRaises(m.EnergyError): m.step(tiny,state,1e-6)


if __name__=='__main__': unittest.main()
