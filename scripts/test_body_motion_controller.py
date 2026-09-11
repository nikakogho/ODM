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

    def test_stopping_reference_satisfies_plant(self):
        a,b=c.plant(self.p)
        for stop in (.2,.3,.5):
            for t in np.linspace(0,1.,201):
                state,rate,force=c.stopping_reference(self.p,float(t),stop)
                np.testing.assert_allclose(a@state+b[:,0]*force,rate,atol=1e-10,rtol=1e-8)

    def test_stop_position_and_quiet_reference(self):
        for stop in (.2,.3,.5):
            state,rate,force=c.stopping_reference(self.p,stop+.4,stop)
            np.testing.assert_allclose(state,[self.p.speed*stop,0,self.p.speed*stop,0],atol=1e-12)
            np.testing.assert_allclose(rate,0,atol=1e-12);self.assertAlmostEqual(force,0)

    def test_stop_boundaries_continuous_and_command_matches(self):
        for t in (.3,.5):
            # Force has a steep but finite derivative at ramp onset; probe
            # the limit more closely without relaxing the continuity bound.
            left=c.stopping_reference(self.p,t-1e-12,.3);right=c.stopping_reference(self.p,t+1e-12,.3)
            for a,b in zip(left,right):np.testing.assert_allclose(a,b,atol=1e-5)
        state,_,force=c.stopping_reference(self.p,.4,.3)
        self.assertAlmostEqual(c.command(self.p,c.gain(self.p),.4,state,stop_at=.3)[0],force)

    def test_invalid_stopping_profile_rejected(self):
        for value in (True,-1.,.1,float('nan'),float('inf')):
            with self.assertRaises(ValueError):c.stopping_reference(self.p,.4,value)
        with self.assertRaises(ValueError):c.stopping_reference(self.p,-1.,.3)


if __name__=='__main__':unittest.main()
