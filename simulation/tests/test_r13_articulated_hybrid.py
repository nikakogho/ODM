from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_articulated_hybrid as m
from simulation.src.odm_sim import r13_coulomb_traction as contact
from simulation.tests.test_r13_articulated_material import assembled_fixture


def fixture():
    material,s,lower,body=assembled_fixture(); model=m.Model(material,body,contact.Contact(),(m.physical.assembly.Rotor(.001),))
    v=list(s.v); v[14]=2.; state=m.State(replace(s,v=tuple(v)),lower,(0.,),(3.,))
    return model,state


class ArticulatedHybridTests(unittest.TestCase):
    def test_shared_evolution_energy_and_restart(self):
        model,start=fixture(); initial=m.accounted(model,start); state=start
        for _ in range(3): state=m.step(model,state,2e-6,{'torques':(.01,)})
        self.assertNotEqual(state.lower.position,start.lower.position)
        self.assertNotEqual(state.material.q,start.material.q)
        self.assertNotEqual(state.rotor_angles,start.rotor_angles)
        self.assertLess(abs(m.accounted(model,state)-initial),1e-8)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,state))))
        self.assertEqual(restored,state)
        self.assertEqual(m.step(model,restored,2e-6),m.step(model,state,2e-6))

    def test_no_projection_work_renamed_as_heat(self):
        model,start=fixture(); row=m.evaluate(model,start)
        index=model.contact.order
        state=m.project(model,start,(index,))
        self.assertEqual(state.friction_heat,start.friction_heat)
        self.assertLess(state.projection_work,0.)
        self.assertLess(abs(m.accounted(model,state)-m.accounted(model,start)),1e-9)

    def test_snapshot_tamper_and_unresolved_step(self):
        model,state=fixture(); raw=m.snapshot(model,state); raw['state']['rotor_speeds']=(4.,)
        with self.assertRaises(m.EnergyError): m.restore(model,raw)
        with self.assertRaises(m.EnergyError): m.step(model,state,1.)

    def test_explicit_body_parameters_allow_zero_gravity_but_reject_bad_inertia(self):
        model,_=fixture()
        self.assertEqual(replace(model.body,gravity_m_per_s2=0.).gravity_m_per_s2,0.)
        with self.assertRaises(m.EnergyError): replace(model.body,upper_inertia_local_kg_m2=(0.,1.,1.))


if __name__=='__main__': unittest.main()
