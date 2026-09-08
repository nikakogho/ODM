from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_storage_chain as chain
from simulation.src.odm_sim import r13_switched_material as powered
from simulation.tests.test_r13_storage_chain import fixture
from simulation.tests.test_r13_switched_material import fixture as powered_fixture


class CompiledChainTests(unittest.TestCase):
    def test_closed_chain_force_pressure_and_power_reference(self):
        model,state=fixture(); rng=np.random.default_rng(139101)
        for cells in (1,2,4,8):
            current,s=chain.refine_spans(model,state,cells) if cells>1 else (model,state)
            v=rng.normal(size=len(s.q))*.001; s=chain.consistent_state(current,s.q,v)
            fast=replace(current,numerical_backend='compiled')
            force=rng.normal(size=len(s.q))*.001
            a=chain.evaluate(current,s,force); b=chain.evaluate(fast,s,force)
            for key in ('mass','acceleration','energy','power','minimum_normal_per_length','constraint_power','momenta'):
                np.testing.assert_allclose(a[key],b[key],rtol=1e-9,atol=1e-9)
            self.assertLess(abs(a['energy_rate']-b['energy_rate']),1e-9)

    def test_powered_evolution_exact_restart_and_backend_binding(self):
        model,state=powered_fixture(); fast=replace(model,material=replace(model.material,numerical_backend='compiled'))
        controls=powered.topology.Controls(duty=.1)
        a=state; b=state
        for _ in range(3): a=powered.step(model,a,1e-6,controls); b=powered.step(fast,b,1e-6,controls)
        np.testing.assert_allclose(powered.base.packed(a),powered.base.packed(b),rtol=0,atol=1e-9)
        payload=json.loads(json.dumps(powered.snapshot(fast,b)))
        restored=powered.restore(fast,payload)
        self.assertEqual(restored,b)
        self.assertEqual(powered.step(fast,b,1e-6,controls),powered.step(fast,restored,1e-6,controls))
        with self.assertRaises(powered.EnergyError): powered.restore(model,payload)
        self.assertEqual(powered.sources()['numba'],'0.67.0')

    def test_invalid_backend_or_quadrature_not_silently_changed(self):
        model,_=fixture()
        with self.assertRaises(chain.EnergyError): replace(model,numerical_backend='invented')
        with self.assertRaises(chain.EnergyError): replace(model,numerical_backend='compiled',cable=replace(model.cable,elastic_quadrature='fixed'))


if __name__=='__main__': unittest.main()
