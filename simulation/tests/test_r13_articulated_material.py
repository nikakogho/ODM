from dataclasses import replace
from pathlib import Path
import unittest
import numpy as np
from simulation.src.odm_sim import r13_articulated_material as m
from simulation.src.odm_sim import r13_coulomb_traction as contact
from simulation.tests.test_r13_storage_chain import fixture


def assembled_fixture():
    scenario=m.b.load_stage08a_scenario(Path(__file__).resolve().parents[1]/'scenarios/stage_08a_multibody_3d.json')
    model,s=fixture((0.,-scenario.gravity_m_per_s2,0.))
    model=replace(model,cable=replace(model.cable,carrier_mass=scenario.upper_mass_kg,carrier_inertia=scenario.upper_inertia_local_kg_m2))
    world=m.world.from_chart(s)
    position=tuple(map(float,-np.array(scenario.joint_to_upper_com_local_m)-scenario.lower_com_to_joint_local_m))
    lower=m.LowerState(position,(1.,0.,0.,0.),(0.,0.,0.),(0.,0.,0.))
    return model,world,lower,scenario


class ArticulatedMaterialTests(unittest.TestCase):
    def test_joint_and_storage_constraints_solved_with_contact(self):
        model,state,lower,scenario=assembled_fixture()
        # Start with a rotating traction rotor, all body/rope material initially at rest.
        v=list(state.v); v[14]=2.; state=replace(state,v=tuple(v))
        row=m.evaluate(model,state,lower,scenario,contact.Contact())
        self.assertLess(row['constraint_residual'],1e-10); self.assertLess(row['force_residual'],1e-9)
        self.assertLess(row['joint_gap'],1e-14)
        self.assertLess(abs(row['energy_rate']-row['external_power']-row['constraint_power']+row['friction_power_loss']+row['joint_heat_power']),1e-9)

    def test_random_body_rotor_material_power_identity(self):
        model,state,lower,scenario=assembled_fixture(); rng=np.random.default_rng(131601)
        for _ in range(8):
            v=rng.normal(size=len(state.v))*.002; v[14]=2.
            local=m.world.chain.consistent_state(model,(*state.q[:9],0.,0.,0.,*state.q[13:]),v)
            world=m.world.from_chart(local)
            lo=replace(lower,velocity=tuple(map(float,rng.normal(size=3)*.002)),omega=tuple(map(float,rng.normal(size=3)*.002)))
            row=m.evaluate(model,world,lo,scenario,contact.Contact(),rotors=(m.assembly.Rotor(.001),),speeds=(3.,),torques=(.02,))
            self.assertLess(abs(row['energy_rate']-row['external_power']-row['constraint_power']+row['friction_power_loss']+row['joint_heat_power']),1e-8)
            self.assertLess(row['constraint_residual'],1e-9)

    def test_duplicate_or_mismatched_inertia_metadata_rejected(self):
        model,state,lower,scenario=assembled_fixture()
        with self.assertRaises(m.EnergyError): m.assemble(replace(model,cable=replace(model.cable,carrier_mass=1.)),state,lower,scenario)


if __name__=='__main__': unittest.main()
