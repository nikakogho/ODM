import unittest
from dataclasses import replace
import numpy as np
from scripts import impedance_ale_candidate as a


class AleTests(unittest.TestCase):
    def test_axial_taut_recovers_existing_ale(self):
        m=a.Model();y=a.initial(m);y[14:14+3*m.cells].reshape(-1,3)[:,0]+=np.linspace(0,.02,m.cells)
        for u in (-.3,0.,.3):
            y[7]=u
            np.testing.assert_allclose(a.evaluate(m,y)[0],a.base.evaluate(m,y)[0],atol=1e-9)

    def test_internal_change_preserves_boundary_and_global_momentum(self):
        rng=np.random.default_rng(313);m=a.Model(cells=8)
        for _ in range(100):
            y=a.initial(m,gradient=(.99,.04,0),speed=float(rng.uniform(-.5,.5)));y[14:]+=rng.normal(size=48)*.02
            old,_=a.base.evaluate(m,y);new,row=a.evaluate(m,y);d=new-old
            np.testing.assert_array_equal(d[:14],np.zeros(14))
            np.testing.assert_allclose(d[14:38].reshape(8,3).sum(axis=0),0,atol=1e-12)
            np.testing.assert_allclose(d[38:].reshape(8,3).sum(axis=0),0,atol=1e-10)
            self.assertGreaterEqual(row['numerical_energy_defect_rate'],-1e-8)

    def test_energy_derivative_including_gravity(self):
        m=a.Model(cells=4,gravity=(0.,-9.81,0.));y=a.initial(m,gradient=(1.02,.02,0),speed=-.2)
        y[14:]+=np.random.default_rng(6).normal(size=24)*.001
        dy,row=a.evaluate(m,y,drive_force=2.)
        eps=1e-6;derivative=(a.evaluate(m,y+eps*dy,2.)[1]['energy']-a.evaluate(m,y-eps*dy,2.)[1]['energy'])/(2*eps)
        self.assertAlmostEqual(derivative+row['numerical_energy_defect_rate'],row['external_power'],places=6)


if __name__=='__main__':unittest.main()
