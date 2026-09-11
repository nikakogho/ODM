import unittest
from unittest.mock import patch
from dataclasses import replace
import numpy as np
from scripts import implicit_hybrid_candidate as candidate
from experiments import variational_electrical as d,variational_winding as w,variational_hybrid as h
from simulation.src.odm_sim.r30_winding_inputs import reference


class ImplicitHybridTests(unittest.TestCase):
    def model(self):return d.Model(w.Model(cells=1,ea=100.),d.electrical.from_inputs(reference()),'compiled')

    def test_free_and_static_topologies_match_reference(self):
        m=self.model()
        for caps in ((0.,0.),(10.,0.),(0.,10.),(10.,10.)):
            a=h.State(d.initial(m,stretch=1.001));b=a
            for _ in range(3):
                a=h.step(m,a,1e-5,clutch_capacity=caps[0],brake_capacity=caps[1],request=-1.)
                b=candidate.step(m,b,1e-5,clutch_capacity=caps[0],brake_capacity=caps[1],request=-1.)
            self.assertEqual(a.modes,b.modes)
            for key in ('q','v','circuit'):np.testing.assert_allclose(getattr(a.drive,key),getattr(b.drive,key),atol=1e-7,rtol=0.)

    def test_slipping_clutch_synchronization_and_heat(self):
        m=self.model();start=d.initial(m);v=list(start.v);v[-1]=-.01;s=h.State(replace(start,v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=candidate.step(m,s,1e-5,clutch_capacity=1.)
        self.assertGreater(s.drive.clutch_heat,0.);self.assertLess(abs(h.accounted(m,s)-energy),1e-7)
        self.assertTrue(any(event['reason']=='zero_slip' for event in s.events))

    def test_capacity_drop_and_inside_interval_failure(self):
        m=self.model();s=candidate.step(m,h.State(d.initial(m,stretch=1.01)),1e-5,clutch_capacity=10.,brake_capacity=10.);self.assertEqual(s.modes,(0,0))
        released=candidate.step(m,s,1e-5,clutch_capacity=10.,brake_capacity=.001);self.assertNotEqual(released.modes[1],0);self.assertGreater(released.drive.brake_heat,0.)
        base=d.initial(m);q=list(base.q);v=list(base.v);q[-2]=m.electrical.gear.ratio*.8/m.electrical.gear.mesh_stiffness;v[-2]=16.;s=h.State(replace(base,q=tuple(q),v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=candidate.step(m,s,.0001,clutch_capacity=1.,brake_capacity=10.)
        events=[x for x in s.events if x['reason']=='capacity'];self.assertTrue(events);self.assertLess(max(x['bracket_end']-x['bracket_start'] for x in events),1e-9);self.assertLess(abs(h.accounted(m,s)-energy),1e-6)

    def test_event_refinement_and_spatial_momenta(self):
        m=self.model();base=d.initial(m);v=list(base.v);v[-1]=-.1;start=h.State(replace(base,v=tuple(v)));ends=[];before=w.evaluate(m.mechanical,start.drive.q,start.drive.v)
        for count,dt in ((2,.0001),(4,.00005)):
            s=start
            for _ in range(count):s=candidate.step(m,s,dt,clutch_capacity=1.)
            ends.append(s);after=w.evaluate(m.mechanical,s.drive.q,s.drive.v)
            for key in ('momentum','angular_momentum'):np.testing.assert_allclose(after[key],before[key],atol=1e-9,rtol=0.)
        for key in ('q','v'):np.testing.assert_allclose(getattr(ends[0].drive,key),getattr(ends[1].drive,key),atol=1e-6,rtol=0.)
        self.assertLess(abs(ends[0].events[0]['time']-ends[1].events[0]['time']),1e-7)

    def test_two_ports_have_independent_passive_heat(self):
        m=self.model();base=d.initial(m);v=list(base.v);v[6]=.02;v[-1]=-.1;s=h.State(replace(base,v=tuple(v)));energy=h.accounted(m,s)
        for _ in range(20):s=candidate.step(m,s,.0001,clutch_capacity=1.,brake_capacity=1.)
        self.assertGreater(s.drive.clutch_heat,0.);self.assertGreater(s.drive.brake_heat,0.);self.assertLess(abs(h.accounted(m,s)-energy),1e-6);self.assertLess(abs(s.projection_work),1e-8)

    def test_numerical_retry_splits_without_swallowing_budget_failures(self):
        m=self.model();start=h.State(d.initial(m));calls=[]
        def advance(model,s,dt,**commands):
            calls.append(dt)
            if dt>5e-5:raise candidate.implicit.NumericalResolutionError('fixture')
            return replace(s,drive=replace(s.drive,time=s.drive.time+dt))
        with patch.object(candidate,'_step',side_effect=advance):end=candidate.step(m,start,1e-4)
        self.assertEqual(end.drive.time,1e-4);self.assertEqual(len(calls),3)
        with patch.object(candidate,'_step',side_effect=RuntimeError('budget')):
            with self.assertRaises(RuntimeError):candidate.step(m,start,1e-4)


if __name__=='__main__':unittest.main()
