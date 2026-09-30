from dataclasses import replace
import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_valves as a,n10_pneumatic as p


class Tests(unittest.TestCase):
    def test_analytic_release_and_mechanical_return(self):
        m=a.Parameters();start=np.array((0.,1.,0.));duration=.03
        on=p.Control(release=True)
        result=solve_ivp(lambda t,y:a.evaluate(m,y,on,50.)[0],(0.,duration),start,rtol=1e-10,atol=1e-12)
        self.assertTrue(result.success);s=result.y[:,-1]
        expected=np.exp(-duration/m.release_time_constant_s)
        np.testing.assert_allclose(s,(1.-expected,expected,duration*m.coil_power_W/m.supply_efficiency),atol=1e-10)
        off=replace(on,powered=False)
        result=solve_ivp(lambda t,y:a.evaluate(m,y,off,50.)[0],(0.,duration),s,rtol=1e-10,atol=1e-12)
        decay=np.exp(-duration/m.return_time_constant_s)
        np.testing.assert_allclose(result.y[:,-1],(s[0]*decay,1.-(1.-s[1])*decay,s[2]),atol=1e-10)

    def test_finite_bus_power_and_undervoltage(self):
        m=a.Parameters();control=p.Control(release=True);cap=.001
        def rhs(t,y):
            rate,row=a.evaluate(m,y[:3],control,y[3])
            return np.r_[rate,-row['bus_current_A']/cap]
        start=np.array((0.,1.,0.,25.))
        sol=solve_ivp(rhs,(0.,.4),start,rtol=1e-10,atol=1e-12)
        self.assertTrue(sol.success);end=sol.y[:,-1]
        self.assertLess(end[3],20.01);self.assertGreaterEqual(end[3],20.)
        self.assertAlmostEqual(.5*cap*end[3]**2+end[2],.5*cap*25.**2,delta=1e-9)
        self.assertLess(a.evaluate(m,end[:3],control,end[3])[1]['pilot_power_W'],.01)

    def test_commands_bounds_and_bad_parameters(self):
        m=a.Parameters()
        for bus in (10.,20.,22.,24.,50.):
            for control in (p.Control(),p.Control(release=True),p.Control(release=True,powered=False)):
                for state in ((0.,0.,0.),(1.,1.,0.)):
                    rates,row=a.evaluate(m,state,control,bus)
                    self.assertTrue(all(x>=0 for x in rates[:2]) if state[0]==0 else all(x<=0 for x in rates[:2]))
                    self.assertAlmostEqual(row['bus_current_A']*bus,rates[2])
        for kwargs in ({'supply_efficiency':1.1},{'return_time_constant_s':0.},{'dropout_voltage_V':24.}):
            with self.assertRaises(ValueError):a.Parameters(**kwargs)
        for state in ((-1.,0.,0.),(0.,1.1,0.),(0.,1.,-1.)):
            with self.assertRaises(ValueError):a.validate(state)


if __name__=='__main__':unittest.main()
