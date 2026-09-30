import math,unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_service_control as control,run_n10_service as service


class Tests(unittest.TestCase):
    def test_four_quadrant_inverse_and_zero_limits(self):
        for force in (-2000.,-10.,0.,10.,2000.):
            for speed in (-100.,-.01,0.,.01,100.):
                result=control.compensate(force,speed)
                self.assertAlmostEqual(result-.06*abs(result)*math.tanh(speed/.01),force,delta=1e-10)
                self.assertEqual(control.compensate(force,speed,loss_fraction=0.),force)
        for kw in (dict(loss_fraction=-1.),dict(loss_fraction=.6),dict(speed_scale_rad_s=0.)):
            with self.assertRaises(ValueError):control.compensate(100.,1.,**kw)

    def test_independent_lumped_control_screen(self):
        # No cable, brake or pneumatic qualification: a bounded controller
        # calculation catches sign/steady-offset defects before costly joins.
        for travel in (-.1,.1):
            def rhs(t,y):
                q,v,force=y;target,velocity,accel=service.target(t,1.,travel)
                requested=-120*9.81+120*accel-4000*(q-target)-1000*(v-velocity)
                demanded=control.compensate(float(requested),float(v/.057))
                net=force-.06*abs(force)*math.tanh(v/(.057*.01))+120*9.81
                return (v,net/160.,(demanded-force)/.001)
            sol=solve_ivp(rhs,(.4,1.8),(1.,0.,-120*9.81),method='Radau',rtol=1e-8,atol=1e-10,max_step=.002)
            self.assertTrue(sol.success);self.assertLess(abs(sol.y[0,-1]-1.-travel),.005)
            self.assertLess(abs(sol.y[1,-1]),.01)
            self.assertTrue(np.all(np.isfinite(sol.y)))


if __name__=='__main__':unittest.main()
