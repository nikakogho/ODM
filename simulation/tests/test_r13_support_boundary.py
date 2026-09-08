from dataclasses import replace
import json
from pathlib import Path
import unittest
import numpy as np
from simulation.src.odm_sim import r13_support_boundary as b
from simulation.src.odm_sim import r13_switched_material as m
from simulation.tests.test_r13_material_thermal import compiled_fixture


def fixture():
    model,state=compiled_fixture()
    target=tuple(map(float,np.array(state.material.q[6:9])+(.001,0.,0.)))
    receiver=b.ReceiverSpring(target,1000.,2.,1000.)
    point=(0.,0.,.1); normal=(0.,0.,-1.)
    offset=-state.lower.position[2]-.1+.001
    pad=b.Pad(point,normal,offset,1000.,100.,1000.)
    return replace(model,receiver=receiver,pads=(pad,)),state


class SupportBoundaryTests(unittest.TestCase):
    def test_disabled_trace_matches_frozen_baseline(self):
        baseline=json.loads((Path(__file__).resolve().parents[1]/'scenarios/r13_support_off_baseline.json').read_text(encoding='utf-8'))
        model,state=compiled_fixture(); controls=m.topology.Controls(**baseline['controls'])
        for i,row in enumerate(baseline['rows']):
            index=len(m.base.mechanical.packed(state))-1
            self.assertEqual(state.boundary_heat,0.)
            np.testing.assert_array_equal(np.delete(m.base.packed(state),index),row['packed'])
            if i<len(baseline['rows'])-1: state=m.step(model,state,1e-6,controls)

    def test_seeded_receiver_and_rotated_pad_power_identities(self):
        model,state=fixture(); rng=np.random.default_rng(13302)
        for _ in range(100):
            p=rng.normal(size=3)*.001+model.receiver.target; v=rng.normal(size=3)*.03
            row=b.receiver_port(model.receiver,p,v)
            self.assertLess(abs(row['force']@v+row['potential_rate']+row['heat_power']),1e-12)
            q=m.base.mechanical.world.quaternion_from_vector(rng.normal(size=3))
            lower=replace(state.lower,position=tuple(map(float,rng.normal(size=3)*.01)),quaternion=q,
                          velocity=tuple(map(float,rng.normal(size=3)*.03)),omega=tuple(map(float,rng.normal(size=3)*.03)))
            pad=replace(model.pads[0],plane_offset=.2)
            row=b.pad_port(pad,lower)
            power=row['force']@lower.velocity+row['torque']@lower.omega
            self.assertLess(abs(power+row['potential_rate']+row['heat_power']),1e-11)
            self.assertGreaterEqual(row['heat_power'],0.)
            np.testing.assert_allclose(row['torque'],np.cross(row['point']-lower.position,row['force']),atol=1e-13)

    def test_separation_capacity_and_parameters(self):
        model,state=fixture(); pad=model.pads[0]
        row=b.pad_port(replace(pad,plane_offset=-10.),state.lower)
        self.assertEqual(row['normal_load'],0.); self.assertEqual(row['energy'],0.)
        with self.assertRaises(b.EnergyError): b.pad_port(replace(pad,capacity=.01),state.lower)
        with self.assertRaises(b.EnergyError): b.receiver_port(replace(model.receiver,capacity=.01),state.material.q[6:9],state.material.v[6:9])
        with self.assertRaises(b.EnergyError): replace(pad,normal=(0.,0.,2.))
        with self.assertRaises(b.EnergyError): replace(pad,closing_damping=-1.)
        with self.assertRaises(b.EnergyError): replace(model,pads=[pad])

    def test_common_power_force_balance_and_timestep_guard(self):
        model,state=fixture(); row=m.evaluate(model,state)
        residual=row['energy_rate']+row['friction_power_loss']+row['joint_heat_power']+row['boundary_heat_power']+row['gear_heat_power']+row['electrical_heat_power']-row['external_power']-row['constraint_power']-row['static_power']
        self.assertLess(abs(residual),1e-8)
        self.assertLess(row['force_residual'],1e-8); self.assertLess(row['constraint_residual'],1e-9)
        with self.assertRaises(b.EnergyError): m.base.mechanical.boundary_timestep(model,state,row,1.)

    def test_evolution_refinement_and_exact_restart(self):
        model,start=fixture(); controls=m.topology.Controls(duty=.1); energy=m.accounted(model,start)
        results=[]
        for dt in (2e-6,1e-6):
            state=start
            for _ in range(round(1e-5/dt)): state=m.step(model,state,dt,controls)
            results.append(state)
            self.assertLess(abs(m.accounted(model,state)-energy),1e-8)
        self.assertGreater(results[0].boundary_heat,0.)
        np.testing.assert_allclose(m.base.packed(results[0]),m.base.packed(results[1]),atol=1e-9,rtol=0)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,results[1]))))
        self.assertEqual(restored,results[1])
        self.assertEqual(m.step(model,restored,1e-6,controls),m.step(model,results[1],1e-6,controls))
        with self.assertRaises(b.EnergyError): m.restore(replace(model,pads=()),m.snapshot(model,results[1]))


if __name__=='__main__': unittest.main()
