import unittest
import numpy as np
from scripts import body_motion_controller as c


class MotionControllerTests(unittest.TestCase):
    def setUp(self):self.p=c.Parameters(160.36,110.,96153.846,92.4556)

    def test_reference_satisfies_independent_plant_equations(self):
        a,b=c.plant(self.p)
        for time in np.linspace(0,.4,101):
            state,rate,force=c.reference(self.p,float(time))
            np.testing.assert_allclose(a@state+b[:,0]*force,rate,atol=1e-11,rtol=1e-9)

    def test_stabilizing_gain_and_exact_feedforward(self):
        a,b=c.plant(self.p);k=c.gain(self.p)
        self.assertLess(max(np.real(np.linalg.eigvals(a-b@k[None,:]))),0.)
        state,_,force=c.reference(self.p,.1);self.assertAlmostEqual(c.command(self.p,k,.1,state)[0],force)

    def test_reference_initial_and_final_conditions(self):
        state,rate,force=c.reference(self.p,0.)
        np.testing.assert_allclose(state,0.,atol=1e-14);np.testing.assert_allclose(rate,0.,atol=1e-12);self.assertAlmostEqual(force,0.)
        state,_,_=c.reference(self.p,.3);self.assertAlmostEqual(state[2],.02);self.assertAlmostEqual(state[3],.1)

    def test_ramp_boundary_is_continuous(self):
        a,da,_=c.reference(self.p,.2-1e-10);b,db,_=c.reference(self.p,.2+1e-10)
        np.testing.assert_allclose(a,b,atol=1e-8);np.testing.assert_allclose(da,db,atol=1e-6)

    def test_invalid_inputs_rejected(self):
        with self.assertRaises(ValueError):c.Parameters(0.,1.,1.,1.)
        with self.assertRaises(ValueError):c.reference(self.p,-1.)


if __name__=='__main__':unittest.main()
