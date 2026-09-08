from dataclasses import replace, fields
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_switched_material as m
from simulation.tests.test_r13_powered_material import fixture as powered_fixture


def fixture():
    model,state=powered_fixture()
    return m.Model(**{x.name:getattr(model,x.name) for x in fields(model)}),m.State(**{x.name:getattr(state,x.name) for x in fields(state)})


class SwitchedMaterialTests(unittest.TestCase):
    def test_power_loss_extinguishes_current_with_event_and_exact_restart(self):
        model,state=fixture(); state=replace(state,electrical=replace(state.electrical,current=.01))
        controls=m.topology.Controls(control_power=False); initial=m.accounted(model,state)
        result=m.step(model,state,1e-6,controls,event_tolerance=1e-12)
        self.assertEqual(result.branches.motor_mode,'open')
        self.assertEqual(result.electrical.current,0.)
        event=result.switch_events[-1]; self.assertEqual(event['reason'],'diode_zero')
        self.assertLess(event['time']-event['bracket_start'],1e-12)
        self.assertLess(abs(m.accounted(model,result)-initial),1e-8)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,result))))
        self.assertEqual(result,restored)
        self.assertEqual(m.step(model,result,1e-6,controls),m.step(model,restored,1e-6,controls))

    def test_bms_opening_and_dump_engagement_localize(self):
        model,state=fixture(); controls=m.topology.Controls(duty=1.)
        model=replace(model,circuit=replace(model.circuit,discharge_limit=.001))
        result=m.step(model,state,2e-6,controls,event_tolerance=1e-12)
        self.assertTrue(result.electrical.bms_open)
        self.assertIn('bms_discharge',[x['reason'] for x in result.switch_events])
        self.assertEqual(result.branches.bms_open,result.electrical.bms_open)
        model,state=fixture(); state=replace(state,electrical=replace(state.electrical,current=-2.))
        model=replace(model,circuit=replace(model.circuit,dump_voltage=50.0001),dump_release_voltage=49.9)
        result=m.step(model,state,2e-6,controls,event_tolerance=1e-12)
        self.assertTrue(result.branches.dump)
        self.assertIn('dump_engage',[x['reason'] for x in result.switch_events])
        self.assertGreater(result.electrical.dump_heat,0.)

    def test_command_loss_is_not_power_loss_and_no_probe_public_acceptance(self):
        model,state=fixture()
        commanded=m.step(model,state,1e-6,m.topology.Controls(duty=0.))
        lost=m.step(model,state,1e-6,m.topology.Controls(control_power=False))
        self.assertEqual(commanded.branches.motor_mode,'pwm')
        self.assertEqual(lost.branches.motor_mode,'diode')
        self.assertGreater(commanded.electrical.current,lost.electrical.current)
        with self.assertRaises(m.EnergyError): m.base.step(model,state,1e-6,m.base.Command(localization_probe=True))

    def test_dump_release_and_open_to_diode_conduction(self):
        model,state=fixture()
        model=replace(model,circuit=replace(model.circuit,dump_voltage=50.1),dump_release_voltage=50.)
        state=replace(state,electrical=replace(state.electrical,bus=50.00001),branches=m.topology.Branches(dump=True))
        controls=m.topology.Controls(contactor=False,motor_isolated=True)
        result=m.step(model,state,1e-6,controls,event_tolerance=1e-12)
        self.assertFalse(result.branches.dump)
        self.assertIn('dump_release',[x['reason'] for x in result.switch_events])
        model,state=fixture()
        state=replace(state,rotor_angles=(-2.,0.,0.),rotor_speeds=((50.-1e-7)/model.circuit.kt,1.,2.),
                      electrical=replace(state.electrical,current=0.))
        controls=m.topology.Controls(contactor=False,control_power=False)
        result=m.step(model,state,1e-6,controls,event_tolerance=1e-12)
        self.assertEqual(result.branches.motor_mode,'diode')
        self.assertLess(result.electrical.current,0.)
        self.assertIn('diode_conduction',[x['reason'] for x in result.switch_events])

    def test_event_refinement_and_invalid_snapshot(self):
        model,state=fixture(); state=replace(state,electrical=replace(state.electrical,current=.01))
        controls=m.topology.Controls(control_power=False)
        coarse=m.step(model,state,1e-6,controls,event_tolerance=1e-11)
        fine=m.step(model,state,.5e-6,controls,event_tolerance=1e-12)
        fine=m.step(model,fine,.5e-6,controls,event_tolerance=1e-12)
        np.testing.assert_allclose(m.base.packed(coarse),m.base.packed(fine),rtol=0,atol=1e-8)
        raw=m.snapshot(model,fine); raw['state']['switch_events'][-1]['time']=1.
        with self.assertRaises(m.EnergyError): m.restore(model,raw)


if __name__=='__main__': unittest.main()
