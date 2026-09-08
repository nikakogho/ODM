from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_articulated_hybrid as m
from simulation.tests.test_r13_articulated_hybrid import fixture


def linked():
    model,state=fixture(); n=len(state.material.v)+6
    model=replace(model,rotors=(m.physical.assembly.Rotor(.001),m.physical.assembly.Rotor(.002)),
                  dry_links=(m.physical.assembly.DryLink(n,n+1,.2,.15),m.physical.assembly.DryLink(n+1,14,.1,.08)))
    return model,replace(state,rotor_angles=(0.,0.),rotor_speeds=(3.,1.))


class DryLinkTests(unittest.TestCase):
    def test_simultaneous_forces_power_and_constraints(self):
        model,state=linked(); row=m.evaluate(model,state)
        self.assertEqual(len(row['modes']),7)
        np.testing.assert_allclose(row['contact_forces'][-2:],(-.15,.08),atol=1e-12)
        self.assertLess(row['force_residual'],1e-8)
        self.assertLess(row['constraint_residual'],1e-8)
        self.assertLess(abs(row['energy_rate']+row['friction_power_loss']+row['joint_heat_power']-
                            row['external_power']-row['constraint_power']-row['static_power']),1e-8)
        self.assertGreater(row['friction_power_loss'],.38)

    def test_evolution_restart_and_source_bound_configuration(self):
        model,state=linked(); initial=m.accounted(model,state)
        for _ in range(3): state=m.step(model,state,1e-6)
        self.assertLess(abs(m.accounted(model,state)-initial),1e-9)
        payload=json.loads(json.dumps(m.snapshot(model,state)))
        restored=m.restore(model,payload)
        self.assertEqual(restored,state)
        self.assertEqual(m.step(model,state,1e-6),m.step(model,restored,1e-6))
        changed=replace(model,dry_links=(replace(model.dry_links[0],static_capacity=.3),model.dry_links[1]))
        with self.assertRaises(m.EnergyError): m.restore(changed,payload)

    def test_zero_capacity_releases_and_projection_uses_joint_mobility(self):
        model,state=linked()
        released=replace(model,dry_links=tuple(replace(x,static_capacity=0.,kinetic_capacity=0.) for x in model.dry_links))
        row=m.evaluate(released,state)
        self.assertEqual(row['modes'][-2:],(2,2))
        np.testing.assert_array_equal(row['contact_forces'][-2:],(0.,0.))
        projected=m.project(model,state,(5,6))
        self.assertAlmostEqual(projected.rotor_speeds[0],projected.rotor_speeds[1],places=12)
        self.assertAlmostEqual(projected.rotor_speeds[1],projected.material.v[14],places=12)
        self.assertLess(abs(m.accounted(model,projected)-m.accounted(model,state)),1e-9)
        self.assertEqual(projected.friction_heat,state.friction_heat)

    def test_invalid_ownership_and_capacities(self):
        model,state=linked(); link=model.dry_links[0]
        with self.assertRaises(m.EnergyError): replace(model,rotors=(replace(model.rotors[0],axis_local=(1.,0.,0.)),model.rotors[1]))
        for kwargs in ({'first':0},{'second':10000}):
            with self.assertRaises(m.EnergyError): replace(model,dry_links=(replace(link,**kwargs),))
        for kwargs in ({'static_capacity':-.1},{'kinetic_capacity':.3},{'second':link.first}):
            with self.assertRaises(m.EnergyError): replace(link,**kwargs)


if __name__=='__main__': unittest.main()
