from dataclasses import asdict
from types import SimpleNamespace
import unittest
from scripts import n10_pi_control as c,n10_absolute_schedule as a


class Tests(unittest.TestCase):
    def test_integral_trapezoid_and_restart(self):
        p=c.Parameters();m=c.Memory(4.,.01,3.)
        actual=m.update(p,4.01,.03,active=True)
        self.assertAlmostEqual(actual.integral_N,2.2)
        self.assertEqual(c.Memory(**asdict(actual)),actual)
        self.assertEqual(actual.update(p,4.02,-.01,active=True),c.Memory(**asdict(actual)).update(p,4.02,-.01,active=True))
    def test_clamp_freeze_recovery(self):
        p=c.Parameters();m=c.Memory(0.,10.,199.)
        self.assertEqual(m.update(p,.01,-100.,active=True).integral_N,200.)
        self.assertEqual(m.update(p,.01,100.,active=True).integral_N,-200.)
        self.assertEqual(m.update(p,.01,100.,active=False).integral_N,199.)
        self.assertLess(c.Memory(0.,1.,200.).update(p,.01,1.,active=True).integral_N,200.)
    def test_invalid_clock_and_inputs(self):
        for time in (-.1,.02,float('nan')):
            with self.assertRaises(ValueError):c.Memory(0.).update(c.Parameters(),time,0.,active=True)
        with self.assertRaises(ValueError):c.Parameters(ki_N_m_s=-1.)
        with self.assertRaises(ValueError):c.force(c.Parameters(),c.Memory(0.),mass=0.,position_error=0.,velocity_error=0.,acceleration=0.)
    def test_no_loss_estimate_or_rotor_speed_dependency(self):
        p=c.Parameters();m=c.Memory(1.,0.,5.);profile=a.Schedule()
        def force(speed):return c.command(p,m,profile,SimpleNamespace(time=1.,q=[0.]*6+[1.],v=[0.]*7+[speed]),length=1.,travel=.4,mass=120.,motion_authorized=True)
        self.assertEqual(force(-100.),force(100.))
    def test_unload_continuity_and_zero(self):
        p=c.Parameters();m=c.Memory(3.,.001,15.);profile=a.Schedule(motion_duration_s=1.5,settle_s=.9)
        s=SimpleNamespace(time=3.,q=[0.]*6+[1.401],v=[0.]*8)
        kw=dict(length=1.,travel=.4,mass=120.,motion_authorized=True)
        f=c.command(p,m,profile,s,**kw)
        self.assertEqual(c.command(p,m,profile,s,**kw,unload_at=3.,unload_force=f),f)
        s.time=3.3
        self.assertAlmostEqual(c.command(p,m,profile,s,**kw,unload_at=3.,unload_force=f),0.,delta=1e-10)
    def test_force_linear_limit(self):
        p=c.Parameters();m=c.Memory(0.,integral_N=7.)
        self.assertAlmostEqual(c.force(p,m,mass=120.,position_error=.01,velocity_error=-.02,acceleration=.1),-1177.2+12.-40.+20.+7.)


if __name__=='__main__':unittest.main()
