from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_drive_world as m
from simulation.tests.test_r13_body_cable import fixture as body_fixture, momentum


def fixture(dt=2e-6):
    mechanical,state=body_fixture()
    g=m.gear.Model(); c=m.circuit.Circuit(inertia=g.motor_inertia)
    d=m.dry.Drive(inertias=(g.output_inertia,.004,.01))
    mechanical=replace(mechanical,rotors=tuple(m.mechanical.rotor.Rotor(j) for j in (g.motor_inertia,*d.inertias)))
    state=replace(state,rotor_angles=(.04,0.,0.,0.),rotor_speeds=(100.,2.,-1.,3.))
    # Explicit friction-limiter reference; the design default disconnects.
    model=m.Model(mechanical,c,g,d,dt,limiter_behavior='friction')
    return model,m.State(state,m.electrical.State(current=2.))


class DriveWorldTests(unittest.TestCase):
    def momentum(self,model,state):
        p,l=momentum(model.mechanical,state.mechanical)
        kin=m.mechanical.body._kinematics(model.mechanical.body,state.mechanical.body)
        for rotor,speed in zip(model.mechanical.rotors,state.mechanical.rotor_speeds):
            suffix='l' if rotor.segment=='lower' else 'u'
            l+=np.asarray(m.mechanical.body.rotate(kin['q'+suffix],rotor.axis))*rotor.inertia*speed
        return p,l

    def test_shared_state_power_and_fault_paths(self):
        for command in (m.Command(duty=.2),m.Command(control_power=False,brake=.5),m.Command(motor_isolated=True,clutch=False),m.Command(contactor=False)):
            model,s=fixture(); initial=m.accounted(model,s); p0,l0=self.momentum(model,s)
            for _ in range(50): s=m.step(model,s,command)
            self.assertEqual(s.electrical.time,s.mechanical.cable.time)
            self.assertLess(abs(m.accounted(model,s)-initial),1e-6)
            self.assertGreater(sum(s.contact_heat),0.)
            p,l=self.momentum(model,s)
            self.assertLess(np.linalg.norm(p-p0),1e-9); self.assertLess(np.linalg.norm(l-l0),1e-9)
            g=model.gear
            self.assertLess(abs(g.motor_capacity*(s.motor_temperature-g.ambient)+s.motor_cooling-s.electrical.motor_heat),1e-8)
            self.assertLess(abs(g.gear_capacity*(s.gear_temperature-g.ambient)+s.gear_cooling-s.gear_heat),1e-8)

    def test_json_restart_exact_across_command_change(self):
        model,s=fixture()
        for _ in range(3): s=m.step(model,s,m.Command(duty=.1))
        recovered=m.restore(model,json.loads(json.dumps(m.snapshot(model,s))))
        command=m.Command(control_power=False,brake=1.)
        self.assertEqual(m.step(model,s,command),m.step(model,recovered,command))

    def test_clock_or_inertia_conflicts_rejected(self):
        model,s=fixture()
        with self.assertRaises(m.EnergyError): m.step(model,replace(s,tick=1))
        with self.assertRaises(m.EnergyError): replace(model,electrical=replace(model.electrical,inertia=.02))

    def test_static_contacts_hold_during_electrical_and_gear_substeps(self):
        model,s=fixture(1e-5)
        model=replace(model,mechanical=replace(model.mechanical,connectors=()))
        physical=replace(s.mechanical,rotor_speeds=(0.,)*4,cable=replace(s.mechanical.cable,b=.2))
        s=replace(s,mechanical=physical,electrical=replace(s.electrical,current=0.))
        for _ in range(50): s=m.step(model,s,m.Command(duty=.2,brake=1.))
        self.assertLess(max(abs(x) for x in s.mechanical.rotor_speeds[1:]),1e-12)
        self.assertLess(max(abs(x) for x in s.mechanical.rotor_angles[1:]),1e-12)
        self.assertEqual(s.contact_heat,(0.,0.,0.))

    def test_open_clutch_does_not_inherit_brake_constraint(self):
        model,s=fixture(1e-5)
        physical=replace(s.mechanical,rotor_speeds=(0.,)*4)
        s=replace(s,mechanical=physical,electrical=replace(s.electrical,current=0.))
        for _ in range(20): s=m.step(model,s,m.Command(duty=.2,brake=1.,clutch=False))
        self.assertGreater(abs(s.mechanical.rotor_speeds[1]),1e-4)


if __name__=='__main__': unittest.main()
