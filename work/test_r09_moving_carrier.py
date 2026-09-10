from dataclasses import replace
import unittest
import numpy as np
from . import r09_moving_carrier as j


class MovingCarrierTests(unittest.TestCase):
    def test_closed_momentum_and_energy_both_transport_directions(self):
        for speed in (.1,-.1):
            m=j.Model();y=j.initial(m,stretch=1.01,speed=speed)
            before=j.evaluate(m,y)[1]
            for _ in range(100):y=j.step(m,y,1e-5)
            after=j.evaluate(m,y)[1]
            np.testing.assert_allclose(after['momentum'],before['momentum'],atol=1e-11,rtol=0.)
            self.assertLess(abs(after['accounted']-before['accounted']),1e-9)
            self.assertGreater(abs(y[3]),0.)

    def test_galilean_boost_is_not_lost_in_material_flux(self):
        m=j.Model();boost=np.array((2.,-.3,.7));a=j.initial(m,stretch=1.01,speed=-.1)
        b=j.initial(m,stretch=1.01,speed=-.1,velocity=tuple(boost));dt=1e-5
        for _ in range(100):a=j.step(m,a,dt);b=j.step(m,b,dt)
        np.testing.assert_allclose(b[:3],a[:3]+boost*dt*100,atol=1e-12,rtol=0.)
        np.testing.assert_allclose(b[3:6],a[3:6]+boost,atol=1e-12,rtol=0.)
        np.testing.assert_allclose(b[6:8],a[6:8],atol=1e-12,rtol=0.)
        size=3*m.cells
        np.testing.assert_allclose(b[8:8+size].reshape(-1,3),a[8:8+size].reshape(-1,3)+boost*dt*100,atol=1e-12,rtol=0.)

    def test_uniform_free_fall_and_total_weight_impulse(self):
        m=j.Model(gravity=(0.,0.,-9.80665));a=j.initial(m,stretch=1.01)
        before=j.evaluate(m,a)[1];dt=1e-5
        for _ in range(100):a=j.step(m,a,dt)
        after=j.evaluate(m,a)[1]
        self.assertAlmostEqual(a[2],-.5*9.80665*(100*dt)**2,places=12)
        np.testing.assert_allclose(after['momentum']-before['momentum'],np.asarray(m.gravity)*after['total_mass']*100*dt,atol=1e-10,rtol=0.)
        self.assertLess(abs(after['accounted']-before['accounted']),1e-9)


if __name__=='__main__':unittest.main()
