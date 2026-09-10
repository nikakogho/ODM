from dataclasses import replace
import unittest
import numpy as np
from . import variational_winding as w,variational_electrical as d,variational_hybrid as h,variational_environment as e,variational_capture as c
from simulation.src.odm_sim.r30_winding_inputs import reference


class CaptureTests(unittest.TestCase):
    def fixture(self):
        m=d.Model(w.Model(ea=100.,outlet=(0.,.2,.1)),d.electrical.from_inputs(reference()));base=e.Environment(m.mechanical)
        s=d.initial(m);v=list(s.v);v[7+3*(m.mechanical.cells-1)]=1.
        s=c.State(h.State(replace(s,v=tuple(v))))
        return m,base,c.Receiver(center=(1.00005,.2,.1)),s

    def test_capture_continuous_state_and_energy(self):
        m,base,r,s=self.fixture();energy=c.accounted(m,base,r,s)
        end=c.step(m,base,r,s,.0001)
        self.assertIsNotNone(end.anchor);self.assertTrue(end.crossed);self.assertFalse(end.failed)
        self.assertGreater(c.hook(m,end)[1][0],0.)
        self.assertLess(abs(c.accounted(m,base,r,end)-energy),1e-7)
        self.assertLess(end.events[0]['bracket_end']-end.events[0]['bracket_start'],1e-9)

    def test_aperture_miss_does_not_attach(self):
        m,base,r,s=self.fixture();r=replace(r,center=(1.00005,.4,.1))
        end=c.step(m,base,r,s,.0001);self.assertTrue(end.crossed);self.assertIsNone(end.anchor);self.assertEqual(end.events[0]['kind'],'miss')

    def test_weak_receiver_releases_without_energy_reset(self):
        m,base,r,s=self.fixture();r=replace(r,capacity=1.);energy=c.accounted(m,base,r,s)
        end=c.step(m,base,r,s,.0001);self.assertTrue(end.failed)
        self.assertEqual([row['kind'] for row in end.events],['capture','receiver_failure'])
        self.assertLess(abs(c.accounted(m,base,r,end)-energy),1e-7)

    def test_capture_time_and_motion_refine(self):
        m,base,r,s=self.fixture();a=c.step(m,base,r,s,.0001);b=c.step(m,base,r,c.step(m,base,r,s,.00005),.00005)
        np.testing.assert_allclose(a.hybrid.drive.q,b.hybrid.drive.q,atol=1e-8,rtol=0.)
        np.testing.assert_allclose(a.hybrid.drive.v,b.hybrid.drive.v,atol=1e-6,rtol=0.)
        self.assertLess(abs(a.events[0]['time']-b.events[0]['time']),1e-9)

    def test_zero_rest_receiver_damping_well_defined_at_capture(self):
        m,base,r,s=self.fixture();q=np.array(s.hybrid.drive.q);v=np.array(s.hybrid.drive.v);x,_=c.hook(m,s)
        spring=e.Spring(e.Point('world',tuple(x)),e.Point('hook'),0.,10.,5.)
        f,heat,u=spring.evaluate(m.mechanical,q,v);self.assertEqual(u,0.);self.assertEqual(heat,5.);self.assertAlmostEqual(f@v,-heat)


if __name__=='__main__':unittest.main()
