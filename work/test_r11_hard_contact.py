import unittest
import numpy as np
from . import r11_hard_contact as h
from . import r09_moving_carrier as material


class HardContactTests(unittest.TestCase):
    def state(self):
        m=material.Model(cells=9,transport='energy_centered',density=.1)
        x=np.linspace(0.,1.,5);p=np.vstack((np.column_stack((x,0*x,0*x)),np.column_stack((x[::-1],0*x+.006,0*x))))
        v=np.zeros_like(p);v[:5,1]=.5;v[5:,1]=-.5
        y=np.concatenate((p[0],v[0],[2.25,0.],p[1:].ravel(),v[1:].ravel(),[0.,0.]))
        return m,y

    def test_collision_heat_and_shared_momentum(self):
        m,y=self.state();before=material.evaluate(m,y)[1]
        z,heat,r=h.project(m,y,.005,.002);after=material.evaluate(m,z)[1]
        self.assertGreater(heat,0.);self.assertGreater(r['impulses'],0)
        self.assertAlmostEqual(after['energy']+heat,before['energy'],places=10)
        np.testing.assert_allclose(after['momentum'],before['momentum'],atol=1e-12)
        np.testing.assert_array_equal(y[8:35],z[8:35])
        self.assertLessEqual(r['velocity_violation'],1e-9)

    def test_nonclosing_projection_is_identity(self):
        m,y=self.state();y[3:6]*=-1.;y[35:62]*=-1.
        z,heat,r=h.project(m,y,.005,.002)
        np.testing.assert_array_equal(z,y);self.assertEqual(heat,0.)

    def test_overlapped_initial_state_is_rejected(self):
        m,y=self.state();y[8:35].reshape(9,3)[4:,1]=.004
        with self.assertRaises(ValueError):h.project(m,y,.005,.002)

    def test_closest_points_match_independent_distance(self):
        from simulation.src.odm_sim.r11_spatial_cable import segment_distance
        rng=np.random.default_rng(3)
        for _ in range(100):
            p=rng.normal(size=(4,3));distance,*_=h.closest(*p)
            self.assertAlmostEqual(distance,segment_distance(*p),places=12)
