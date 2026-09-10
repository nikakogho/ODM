from dataclasses import replace
import unittest
from simulation.src.odm_sim import r14_transfer_1d as t


class DrivePortTests(unittest.TestCase):
    def test_identity_port_preserves_every_mechanical_state_exactly(self):
        p=t.Parameters();a=t.initial(p);b=a
        for _ in range(2000):
            a=t.step(p,a)
            b,extra=t.driven_step(p,b,(123.,),lambda state,speed,radius,request:(request,(0.,)))
            self.assertEqual(a,b);self.assertEqual(extra,(123.,))

    def test_extra_state_uses_same_runge_kutta_stages(self):
        p=t.Parameters(launch_peak_force=0.)
        s,x=t.driven_step(p,t.initial(p),(1.,),lambda state,speed,radius,request:(0.,(-state[0],)))
        expected=1-p.dt+p.dt**2/2-p.dt**3/6+p.dt**4/24
        self.assertEqual(x[0],expected)

    def test_actual_force_not_requested_force_owns_work(self):
        p=t.Parameters(launch_peak_force=0.);s=t.initial(p)
        for _ in range(100):
            s,_=t.driven_step(p,s,(1.,),lambda state,speed,radius,request:(2.,(0.,)))
        self.assertGreater(s.drive_u,0.);self.assertGreater(s.drive_work,0.)
        self.assertLess(s.maximum_energy_residual,1e-12)

    def test_bad_ports_rejected(self):
        p=t.Parameters();s=t.initial(p)
        for extra,port in (((),lambda *x:(0.,())),((1.,),None),
                            ((1.,),lambda *x:(float('nan'),(0.,))),((1.,),lambda *x:(0.,()))):
            with self.assertRaises(ValueError):t.driven_step(p,s,extra,port)

if __name__=='__main__':unittest.main()
