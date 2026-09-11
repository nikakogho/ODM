import unittest
import numpy as np
from scripts import flux_split_drive as split


class FluxSplitTests(unittest.TestCase):
    def test_locked_clutch_recovers_rigid_join_without_duplicate_inertia(self):
        m=split.Model();a=split.rigid.initial(m,speed=.1);b=split.initial(m,speed=.1);size=14+6*m.mechanical.cells;b[size+2]=.1/m.mechanical.radius
        da,ra=split.rigid.evaluate(m,a,.1);db,rb=split.evaluate(m,b,.1,(100.,0.))
        self.assertEqual(rb['modes'],(0,2));np.testing.assert_allclose(da[:size],db[:size],atol=1e-11,rtol=0.)
        np.testing.assert_allclose(da[size:size+5],db[size+np.array([0,1,3,4,5])],atol=1e-11,rtol=0.);self.assertAlmostEqual(ra['energy'],rb['energy'],places=9)

    def test_hold_and_slip_use_finite_independent_capacities(self):
        m=split.Model();y=split.initial(m,speed=0.);size=14+6*m.mechanical.cells
        dy,row=split.evaluate(m,y,0.,(100.,100.));self.assertEqual(row['modes'],(0,0));self.assertLess(abs(dy[7]),1e-12);self.assertLess(abs(dy[size+2]),1e-12)
        y[size+2]=2.;dy,row=split.evaluate(m,y,0.,(.001,.001));self.assertEqual(row['modes'][0],1);self.assertGreater(dy[size+13],0.)

    def test_randomized_slip_power_and_separate_heat(self):
        rng=np.random.default_rng(2109);m=split.Model();size=14+6*m.mechanical.cells
        for _ in range(50):
            y=split.initial(m,speed=float(rng.uniform(-.2,.2)));y[size:size+6]=[rng.uniform(-3,3),rng.uniform(-20,20),rng.uniform(-2,2),rng.uniform(-.01,.01),50.,50.01]
            dy,row=split.evaluate(m,y,.1,(.02,.03));self.assertLess(abs(row['power_residual']),1e-8);self.assertTrue(np.all(dy[size+13:size+15]>=0.))


if __name__=='__main__':unittest.main()
