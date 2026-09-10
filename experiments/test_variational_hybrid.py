from dataclasses import replace
import unittest
import numpy as np
from . import variational_hybrid as h,variational_electrical as d,variational_winding as w
from simulation.src.odm_sim.r30_winding_inputs import reference


class HybridTests(unittest.TestCase):
    def test_joined_reduced_selection_matches_full_coordinate_oracle(self):
        from . import variational_ports as ports
        from simulation.src.odm_sim import r13_coulomb_modes as modes
        rng=np.random.default_rng(70)
        for cells in (1,8,32):
            m=replace(self.model(),mechanical=replace(self.model().mechanical,cells=cells));s=d.initial(m)
            for moving in (False,True):
                v=np.zeros(m.mechanical.size) if not moving else rng.normal(0,.01,m.mechanical.size)
                state=replace(s,v=tuple(v));mass,_,incidence,acc,target=h.system(m,state)
                for caps in ((0.,0.),(.1,10.),(10.,.1),(10.,10.)):
                    full=modes.choose(np.linalg.inv(mass),v,acc,incidence,np.ones(2),np.zeros((2,m.mechanical.size)),caps,caps,target)
                    self.assertEqual(h.select(m,state,caps),full['modes'])
                    h.fixed_check(m,state,caps,full['modes'])

    def model(self):return d.Model(w.Model(ea=100.,dry_mass=80.,lower_mass=80.,outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()))

    def test_clutch_synchronization_event_accounts_heat_and_momenta(self):
        m=self.model();s=d.initial(m);v=list(s.v);v[-1]=-.1;s=h.State(replace(s,v=tuple(v)))
        energy=h.accounted(m,s);before=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
        end=s
        for _ in range(2):end=h.step(m,end,.0001,clutch_capacity=1.)
        self.assertEqual(end.modes,(0,2));self.assertGreater(end.drive.clutch_heat,0.)
        self.assertTrue(any(e['reason']=='zero_slip' for e in end.events))
        self.assertLess(abs(h.accounted(m,end)-energy),1e-7);self.assertLess(abs(end.projection_work),1e-10)
        after=w.evaluate(m.mechanical,end.drive.q,end.drive.v)
        for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9)

    def test_capacity_drop_releases_static_brake(self):
        m=self.model();s=h.State(d.initial(m,stretch=1.01))
        held=h.step(m,s,1e-5,clutch_capacity=10.,brake_capacity=10.)
        self.assertEqual(held.modes,(0,0));self.assertEqual(held.drive.v[6],0.)
        released=h.step(m,held,1e-5,clutch_capacity=10.,brake_capacity=.001)
        self.assertNotEqual(released.modes[1],0);self.assertGreater(released.drive.v[6],0.)
        self.assertGreater(released.drive.brake_heat,0.)

    def test_event_time_and_state_refine(self):
        m=self.model();base=d.initial(m);v=list(base.v);v[-1]=-.1;s=h.State(replace(base,v=tuple(v)))
        a=s;b=s
        for _ in range(2):a=h.step(m,a,.0001,clutch_capacity=1.)
        for _ in range(4):b=h.step(m,b,.00005,clutch_capacity=1.)
        np.testing.assert_allclose(a.drive.q,b.drive.q,atol=1e-8,rtol=0.)
        np.testing.assert_allclose(a.drive.v,b.drive.v,atol=1e-6,rtol=0.)
        self.assertLess(abs(a.events[0]['time']-b.events[0]['time']),1e-7)

    def test_restart_retains_hybrid_history(self):
        m=self.model();s=h.step(m,h.State(d.initial(m,stretch=1.001)),1e-5,clutch_capacity=10.,brake_capacity=10.)
        self.assertEqual(h.step(m,s,1e-5,clutch_capacity=10.,brake_capacity=10.),h.step(m,replace(s),1e-5,clutch_capacity=10.,brake_capacity=10.))

    def test_simultaneous_ports_have_separate_passive_heat(self):
        m=self.model();base=d.initial(m);v=list(base.v);v[6]=.02;v[-1]=-.1;s=h.State(replace(base,v=tuple(v)))
        energy=h.accounted(m,s)
        for _ in range(20):s=h.step(m,s,.0001,clutch_capacity=1.,brake_capacity=1.)
        self.assertGreater(s.drive.clutch_heat,0.);self.assertGreater(s.drive.brake_heat,0.)
        self.assertLess(abs(h.accounted(m,s)-energy),1e-6);self.assertLess(abs(s.projection_work),1e-8)

    def test_capacity_event_is_bracketed_inside_fixed_command_interval(self):
        m=self.model();base=d.initial(m);q=list(base.q);v=list(base.v)
        q[-2]=m.electrical.gear.ratio*.8/m.electrical.gear.mesh_stiffness;v[-2]=16.
        s=h.State(replace(base,q=tuple(q),v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=h.step(m,s,.0001,clutch_capacity=1.,brake_capacity=10.)
        events=[e for e in s.events if e['reason']=='capacity']
        self.assertTrue(events)
        self.assertLess(max(e['bracket_end']-e['bracket_start'] for e in events),1e-9)
        self.assertGreater(s.drive.clutch_heat,0.)
        self.assertLess(abs(h.accounted(m,s)-energy),1e-6)


if __name__=='__main__':unittest.main()
