import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_sync_brake_reference as b


class Tests(unittest.TestCase):
    def test_passivity_and_delayed_ramp(self):
        for w in (-100.,-.01,0.,.01,100.):
            self.assertEqual(b.torque(w,.04,.4),0.)
            self.assertLessEqual(b.torque(w,.2,.4)*w,0.)
            self.assertLessEqual(abs(b.torque(w,.075,.4)),.2)
        self.assertEqual(b.torque(.1,1.,0.),0.)
    def test_scalar_analytical_damping_and_owned_heat(self):
        j=.1;cap=.02;eps=.01;v0=.02;duration=.1
        def rhs(t,y):
            tau=b.torque(y[0],1.,cap,epsilon=eps)
            return [tau/j,-tau*y[0]]
        s=solve_ivp(rhs,(0.,duration),[v0,0.],rtol=1e-10,atol=1e-13)
        exact=eps*np.arcsinh(np.sinh(v0/eps)*np.exp(-cap*duration/(j*eps)))
        self.assertAlmostEqual(s.y[0,-1],exact,delta=1e-11)
        self.assertAlmostEqual(.5*j*s.y[0,-1]**2+s.y[1,-1],.5*j*v0*v0,delta=1e-12)
    def test_invalid_law(self):
        for kw in ({'capacity':-.1},{'capacity':.1,'delay':-1.},{'capacity':.1,'epsilon':0.}):
            with self.assertRaises(ValueError):b.torque(.1,.2,**kw)


if __name__=='__main__':unittest.main()
