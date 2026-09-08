from dataclasses import replace
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_adaptive_trial as a
from simulation.src.odm_sim import r13_finite_inventory as m
from simulation.tests.test_r13_finite_inventory import fixture
from simulation.tests.test_r13_material_thermal import compiled_fixture
from simulation.src.odm_sim import r13_coulomb_modes as modes


class AdaptiveTrialTests(unittest.TestCase):
    def test_oscillator_and_small_increment_on_large_store(self):
        settings=a.Settings(rtol=1e-10,atol=1e-12,max_step=.01)
        y=np.array((1.,0.,50.))
        delta=a.increment(settings,y,.1,lambda z,f:np.array((z[1],-100*z[0],-1e-13)),.01)
        np.testing.assert_allclose(y[:2]+delta[:2],(np.cos(1.),-10*np.sin(1.)),rtol=0,atol=1e-10)
        self.assertAlmostEqual(delta[2]/-1e-14,1.,places=12)

    def test_budget_and_invalid_settings_fail_explicitly(self):
        with self.assertRaisesRegex(a.EnergyError,'budget'):
            a.increment(a.Settings(evaluation_budget=1),np.ones(1),1e-5,lambda y,f:y,1e-5)
        for params in ({'wave_fraction':1.1},{'rtol':0.},{'atol':float('nan')},{'evaluation_budget':True}):
            with self.assertRaises(a.EnergyError): a.Settings(**params)
        with self.assertRaises(a.EnergyError): a.increment(a.Settings(),np.ones(1),1e-5,lambda y,f:np.ones(2),1e-5)

    def test_powered_reference_refinement_and_exact_restart(self):
        model,start=compiled_fixture(); adaptive=replace(model,adaptive=a.Settings(rtol=1e-9,atol=1e-12),compensate_battery_updates=True)
        reference=replace(model,compensate_battery_updates=True)
        expected=start
        for _ in range(4): expected=m.base.step(reference,expected,1e-6)
        actual=m.base.step(adaptive,start,4e-6)
        np.testing.assert_allclose(m.base.base.packed(actual),m.base.base.packed(expected),rtol=0,atol=1e-9)
        self.assertLess(abs(m.base.accounted(adaptive,actual)-m.base.accounted(adaptive,start)),1e-8)
        restored=m.base.restore(adaptive,json.loads(json.dumps(m.base.snapshot(adaptive,actual))))
        self.assertEqual(m.base.step(adaptive,actual,2e-6),m.base.step(adaptive,restored,2e-6))
        with self.assertRaises(m.EnergyError): m.base.restore(replace(adaptive,adaptive=replace(adaptive.adaptive,rtol=1e-8)),m.base.snapshot(adaptive,actual))

    def test_inventory_rebound_modes_and_restart_match_reference(self):
        model,start=fixture(.3); adaptive=replace(model,adaptive=a.Settings(rtol=1e-9,atol=1e-12))
        reference=m.step(model,start,2e-6,event_tolerance=1e-12)
        actual=m.step(adaptive,start,2e-6,event_tolerance=1e-12)
        self.assertEqual(actual.inventory_mode,reference.inventory_mode)
        self.assertEqual([e['kind'] for e in actual.inventory_events],[e['kind'] for e in reference.inventory_events])
        np.testing.assert_allclose(m.base.base.packed(actual),m.base.base.packed(reference),rtol=0,atol=1e-8)
        restored=m.restore(adaptive,json.loads(json.dumps(m.snapshot(adaptive,actual))))
        self.assertEqual(m.step(adaptive,actual,1e-6),m.step(adaptive,restored,1e-6))

    def test_mobility_congruence_accepts_roundoff_not_negative_physics(self):
        rng=np.random.default_rng(13307)
        def check(p):
            n=len(p); modes.validate(p,np.zeros(n),np.zeros(n),np.ones((n,1)),np.ones(1),np.zeros((1,n)),np.ones(1),np.ones(1),np.zeros(1))
        for n in (8,26,38):
            b=rng.normal(size=(n,n-3))*np.geomspace(.1,1000.,n)[:,None]
            p=b@b.T; check(p)
            bad=p.copy(); bad[0,0]=-1.
            with self.assertRaises(m.EnergyError): check(bad)
            bad=p.copy(); bad[0,-1]+=1.
            with self.assertRaises(m.EnergyError): check(bad)

    def test_stiff_internal_cap_is_plain_float_and_has_headroom(self):
        from simulation.tests.r13_stiff_fixture import fixture as stiff_fixture
        model,state=stiff_fixture(1); model=replace(model,adaptive=a.Settings(rtol=1e-8,atol=1e-11))
        result=m.base.step(model,state,1e-7)
        self.assertEqual(result.material.time,1e-7)
        self.assertLess(abs(m.base.accounted(model,result)-m.base.accounted(model,state)),1e-8)
        with self.assertRaisesRegex(m.EnergyError,'wave timestep'):
            m.base.base.mechanical.step(model,state,1e-3)


if __name__=='__main__': unittest.main()
