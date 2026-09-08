from dataclasses import replace
import unittest
import numpy as np
from simulation.src.odm_sim import r13_electrical_port as m
from simulation.src.odm_sim import r08_circuit as circuit
from simulation.src.odm_sim import r13_rotor_carrier as rotor
from simulation.src.odm_sim import r13_body_cable as body
from simulation.tests.test_r13_body_cable import fixture


class ElectricalOwnedRotorTests(unittest.TestCase):
    def fixture(self):
        c=circuit.Circuit(); model,s=fixture()
        model=replace(model,rotors=(rotor.Rotor(c.inertia),))
        s=replace(s,rotor_angles=(0.,),rotor_speeds=(10.,))
        return c,model,s,m.State(current=2.)

    def test_one_owned_rotor_energy_and_reaction(self):
        c,model,s,e=self.fixture()
        initial=body.evaluate(model,s)['energy']+m.energy(c,e); initial_pose=s.body[:7]
        for _ in range(100): s,e=m.step(c,model,s,e,0,.2,.00001)
        final=body.evaluate(model,s)['energy']+m.energy(c,e)+m.heat(e)-s.constraint_work
        self.assertLess(abs(final-initial),1e-7)
        self.assertEqual(s.body[:7],initial_pose)
        self.assertGreater(np.linalg.norm(s.body[23:26]),0.)
        self.assertNotEqual(s.rotor_speeds,(10.,))

    def test_physical_power_loss_is_not_command_zero(self):
        c,model,s,e=self.fixture()
        powered=m.step(c,model,s,e,0,0.,.00001)[1]
        unpowered=m.step(c,model,s,e,0,0.,.00001,control_power=False)[1]
        isolated=m.step(c,model,s,e,0,0.,.00001,motor_isolated=True)[1]
        self.assertNotEqual(powered.current,unpowered.current)
        self.assertGreater(isolated.snubber_heat,0.)
        self.assertEqual(powered.snubber_heat,0.)

    def test_fault_paths_preserve_passivity(self):
        for switches in ({'contactor':False},{'control_power':False},{'motor_isolated':True},{'force_dump':True}):
            c,model,s,e=self.fixture(); initial=body.evaluate(model,s)['energy']+m.energy(c,e)
            for _ in range(100): s,e=m.step(c,model,s,e,0,.1,1e-5,**switches)
            final=body.evaluate(model,s)['energy']+m.energy(c,e)+m.heat(e)-s.constraint_work
            self.assertLess(abs(final-initial),1e-7)

    def test_conflicting_motor_inertia_rejected(self):
        c,model,s,e=self.fixture()
        with self.assertRaises(m.EnergyError): m.step(replace(c,inertia=.1),model,s,e,0,.1,1e-5)


if __name__=='__main__': unittest.main()
