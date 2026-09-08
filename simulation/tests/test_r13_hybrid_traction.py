import unittest
from dataclasses import replace
import numpy as np
from simulation.tests.test_r13_static_traction import prepared
from simulation.src.odm_sim import r13_hybrid_traction as m


class HybridTractionTests(unittest.TestCase):
    def test_zero_crossing_is_not_shifted_by_a_physical_speed_deadband(self):
        model,s,force=prepared(); v=np.zeros(len(s.q)); v[14]=-1e-11
        s=m.contact.sliding.chain.consistent_state(model,s.q,v)
        config=m.contact.Contact(mu_static=0.,mu_kinetic=0.,brake_torque=.1)
        with self.assertRaises(m.Transition): m.fixed_evaluation(model,s,config,force,(2,2,2,2,1))

    def test_loaded_sticking_has_no_fictitious_heat_or_motion(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        state=m.State(s); config=m.contact.Contact(mu_static=.5,brake_torque=.1)
        for _ in range(5): state=m.step(model,state,1e-5,config,force)
        self.assertTrue(all(mode==0 for mode in state.modes))
        self.assertEqual(state.friction_heat,0.)
        self.assertLess(abs(state.projection_work),1e-15); self.assertLess(abs(state.static_work),1e-15)
        self.assertLess(np.max(abs(np.array(state.mechanical.v))),1e-9)

    def test_changed_brake_command_reselects_the_physical_mode(self):
        model,s,force=prepared(); force[12]-=.1; force[13]-=.1
        config=m.contact.Contact(mu_static=.5,brake_torque=.1)
        held=m.step(model,m.State(s),1e-5,config,force)
        released=m.step(model,held,1e-5,replace(config,brake_torque=0.),force)
        self.assertEqual(released.modes[-1],2)
        self.assertGreater(abs(released.mechanical.v[14]),1e-6)

    def test_sliding_to_sticking_event_has_separate_projection_work(self):
        model,s,force=prepared(); model=replace(model,cable=replace(model.cable,rotor_inertia=.0001))
        # Rebalance after changing the owned rotor inertia.
        base=m.contact.sliding.chain.evaluate(model,s); force=-base['mass']@base['acceleration']
        v=np.zeros(len(s.q)); v[14]=.005; s=m.contact.sliding.chain.consistent_state(model,s.q,v)
        state=m.State(s); initial=m.contact.sliding.chain.evaluate(model,s)['energy']; config=m.contact.Contact(brake_torque=.1)
        state=m.step(model,state,1e-5,config,force)
        self.assertTrue(state.events); self.assertEqual(state.modes[-1],0)
        row=m.contact.sliding.chain.evaluate(model,state.mechanical)
        error=row['energy']+state.friction_heat-state.mechanical.work-state.mechanical.constraint_work-state.static_work-state.projection_work-initial
        self.assertLess(abs(error),1e-9); self.assertLess(abs(state.projection_work),1e-12)
        self.assertGreater(state.friction_heat,0.)


if __name__=='__main__': unittest.main()
