import unittest
from dataclasses import replace
import numpy as np
from scripts import ale_reel_drive as j


class AleDriveTests(unittest.TestCase):
    def test_output_inertia_owned_once(self):
        m=j.Model();self.assertEqual(m.effective.dry_inertia,m.mechanical.dry_inertia+m.gear.output_inertia)
        y=j.initial(m);size=14+6*m.mechanical.cells;row=j.evaluate(m,y)[1];base=j.reel.evaluate(m.effective,y[:size])[1]
        c=m.gear.circuit;expected=.5*c.bus_capacity*50**2+.5*c.chemical_capacity*(50**2-c.empty_voltage**2)
        self.assertAlmostEqual(row['energy']-base['energy'],expected,places=9)

    def test_randomized_actual_network_power_balance(self):
        rng=np.random.default_rng(2209);m=j.Model();size=14+6*m.mechanical.cells
        for _ in range(50):
            y=j.initial(m,speed=float(rng.uniform(-.2,.2)));y[size:size+5]=[rng.uniform(-3,3),rng.uniform(-20,20),rng.uniform(-.01,.01),50.,50.01]
            for isolated in (False,True):
                dy,row=j.evaluate(m,y,.2,connected=not isolated,isolated=isolated,dump=False)
                self.assertLess(abs(row['power_residual']),1e-8);self.assertTrue(np.all(dy[size+5:size+12]>=0.))

    def test_zero_current_does_not_immediately_become_commanded_torque(self):
        m=j.Model();y=j.initial(m,speed=0.);size=14+6*m.mechanical.cells;a,ra=j.evaluate(m,y,0.);b,rb=j.evaluate(m,y,.2)
        self.assertGreater(b[size],a[size]);self.assertEqual(ra['mesh_torque'],rb['mesh_torque']);np.testing.assert_allclose(a[:size],b[:size],atol=0.,rtol=0.)


if __name__=='__main__':unittest.main()
