from dataclasses import replace,fields
import json
import unittest
import numpy as np
from simulation.src.odm_sim import r13_finite_inventory as m
from simulation.tests.test_r13_inventory_contact import fixture as moving_fixture
from simulation.tests.test_r13_material_thermal import compiled_fixture


def fixture(restitution=0.):
    model,state=moving_fixture(); state=m.State(**{x.name:getattr(state,x.name) for x in fields(state)})
    w=state.material.q[16]
    return replace(model,inventory_limits=m.limits.Limits(w-1e-7,w+.01,restitution)),state


class FiniteInventoryTests(unittest.TestCase):
    def test_empty_event_holds_on_shared_clock_and_accounts_impulse(self):
        model,start=fixture(); result=m.step(model,start,2e-6,event_tolerance=1e-12)
        self.assertEqual(result.inventory_mode,'empty'); self.assertEqual(result.material.time,2e-6)
        self.assertEqual(result.material.q[16],model.inventory_limits.minimum)
        self.assertLess(abs(result.material.v[15]),1e-10)
        self.assertEqual([x['kind'] for x in result.inventory_events],['impact'])
        self.assertLess(result.inventory_events[0]['time']-result.inventory_events[0]['bracket_start'],1e-12)
        self.assertGreater(result.inventory_loss,0.)
        self.assertLess(abs(m.accounted(model,result)-m.accounted(model,start)),1e-8)
        held=m.step(model,result,1e-6)
        self.assertEqual(held.inventory_mode,'empty'); self.assertEqual(held.inventory_events,result.inventory_events)

    def test_rebound_and_exact_restart_before_and_after_boundary(self):
        model,start=fixture(.3)
        before=m.step(model,start,.5e-6)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,before))))
        a=m.step(model,before,1.5e-6,event_tolerance=1e-12); b=m.step(model,restored,1.5e-6,event_tolerance=1e-12)
        self.assertEqual(a,b); self.assertEqual(a.inventory_mode,'free'); self.assertGreater(a.material.v[15],0.)
        restored=m.restore(model,json.loads(json.dumps(m.snapshot(model,a))))
        self.assertEqual(m.step(model,a,1e-6),m.step(model,restored,1e-6))

    def test_held_stop_release_is_unilateral_not_adhesive(self):
        model,state=compiled_fixture(); w=state.material.q[16]
        model=replace(model,inventory_limits=m.limits.Limits(w,w+.01))
        state=replace(state,inventory_mode='empty')
        force=np.zeros(len(state.material.v)); force[15]=1.
        with self.assertRaises(m.limits.Release): m.mechanical.evaluate(model,state,{'force':force})
        row=m.mechanical.evaluate(model,state,{'force':force},_inventory_probe=True)
        self.assertLess(row['inventory_reaction'],0.)

    def test_disabled_wrapper_matches_base_and_probe_not_public(self):
        model,state=compiled_fixture(); state=m.State(**{x.name:getattr(state,x.name) for x in fields(state)})
        self.assertEqual(m.step(model,state,1e-6),m.base.step(model,state,1e-6))
        with self.assertRaises(m.EnergyError): m.base.base.step(model,state,1e-6,m.base.base.Command(inventory_probe=True))
        model,state=fixture()
        bad=replace(state,material=replace(state.material,q=(*state.material.q[:16],model.inventory_limits.minimum-1e-5,*state.material.q[17:])))
        with self.assertRaises(m.EnergyError): m.snapshot(model,bad)

    def test_initial_full_hold_releases_inward_on_shared_clock(self):
        model,state=compiled_fixture(); state=m.State(**{x.name:getattr(state,x.name) for x in fields(state)})
        w=state.material.q[16]; model=replace(model,inventory_limits=m.limits.Limits(w-.01,w))
        state=replace(state,inventory_mode='full'); energy=m.accounted(model,state)
        result=m.step(model,state,1e-6)
        self.assertEqual(result.inventory_mode,'free'); self.assertLess(result.material.v[15],0.)
        self.assertEqual([e['kind'] for e in result.inventory_events],['release'])
        self.assertEqual(result.inventory_events[0]['time'],0.)
        self.assertLess(abs(m.accounted(model,result)-energy),1e-8)

    def test_abrupt_full_stop_retained_contact_failure_is_not_hidden(self):
        model,state=moving_fixture(.1); state=m.State(**{x.name:getattr(state,x.name) for x in fields(state)})
        w=state.material.q[16]; model=replace(model,inventory_limits=m.limits.Limits(w-.01,w))
        with self.assertRaisesRegex(m.EnergyError,'no passive retained-guide inventory impulse'): m.step(model,state,1e-6)

    def test_configuration_and_event_clock_rejection(self):
        model,state=fixture(); result=m.step(model,state,2e-6)
        snapshot=m.snapshot(model,result)
        with self.assertRaises(m.EnergyError): m.restore(replace(model,inventory_limits=replace(model.inventory_limits,restitution=.2)),snapshot)
        bad=replace(result,inventory_events=({**result.inventory_events[0],'time':1.},))
        with self.assertRaises(m.EnergyError): m.snapshot(model,bad)
        with self.assertRaises(m.EnergyError): m.snapshot(model,replace(result,inventory_loss=result.inventory_loss+1.))
        with self.assertRaises(m.EnergyError): replace(model,inventory_limits=m.limits.Limits(.1,model.material.storage.capacity))
        self.assertIsNone(m.limits.crossing(model.inventory_limits,model.inventory_limits.minimum,-1e-16))
        self.assertEqual(m.limits.crossing(model.inventory_limits,model.inventory_limits.minimum,-1e-8),'empty')


if __name__=='__main__': unittest.main()
