from dataclasses import replace
import unittest
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_pneumatic as a


class Tests(unittest.TestCase):
    def test_closed_equilibrium_and_flow_limits(self):
        p=a.Parameters();y=a.initial(p);dy,row=a.evaluate(p,y,a.Control(exhaust_blocked=True))
        np.testing.assert_allclose(dy,0.,atol=1e-10,rtol=0)
        self.assertAlmostEqual(row['pad_force_N'],4595.,places=8)
        self.assertEqual(a.mass_flow(p,2e5,300.,2e5,1e-6),0.)
        self.assertEqual(a.mass_flow(p,2e5,300.,3e5,1e-6),0.)
        flow=a.mass_flow(p,1e6,300.,1e5,1e-6)
        self.assertAlmostEqual(flow,a.mass_flow(p,1e6,300.,2e5,1e-6))
        self.assertAlmostEqual(2*flow,a.mass_flow(p,1e6,300.,1e5,2e-6))
        sonic=1e-6*1e6*np.sqrt(p.gamma/(p.gas_constant*300.))*(2/(p.gamma+1))**((p.gamma+1)/(2*(p.gamma-1)))
        self.assertAlmostEqual(flow,sonic,places=14)

    def test_mass_and_directional_energy_for_fault_combinations(self):
        p=a.Parameters();y=a.initial(p)
        for x in (-.0001,.0005,.003):
            for v in (-.01,0.,.01):
                state=y.copy();state[4]=x;state[5]=v
                for command in (a.Control(release=True),a.Control(),a.Control(powered=False),a.Control(exhaust_blocked=True),a.Control(supply_stuck_open=True),a.Control(leakage_area=1e-7)):
                    dy,row=a.evaluate(p,state,command)
                    self.assertAlmostEqual(dy[0]+dy[2]+dy[6],0.,places=15)
                    eps=1e-8
                    rate=(a.accounted(p,state+eps*dy)-a.accounted(p,state-eps*dy))/(2*eps)
                    self.assertLess(abs(rate),3e-5)
                    self.assertGreaterEqual(row['pad_force_N'],0.)

    def integrate(self,p,y,control,duration,tol=1e-8):
        base=a.accounted(p,y);mass=sum(y[[0,2,6]])
        sol=solve_ivp(lambda t,y:a.evaluate(p,y,control)[0],(0.,duration),y,method='Radau',rtol=tol,atol=tol*1e-3,max_step=.002)
        self.assertTrue(sol.success);end=sol.y[:,-1]
        self.assertLess(abs(a.accounted(p,end)-base),2e-5)
        self.assertAlmostEqual(sum(end[[0,2,6]]),mass,places=12)
        return end

    def test_release_power_loss_and_blocked_exhaust(self):
        p=a.Parameters();start=a.initial(p)
        released=self.integrate(p,start,a.Control(release=True),.15)
        self.assertGreater(released[4],0.);self.assertLess(released[0],start[0])
        self.assertEqual(a.evaluate(p,released,a.Control(release=True))[1]['pad_force_N'],0.)
        stopped=self.integrate(p,released,a.Control(release=True,powered=False),.3)
        blocked=self.integrate(p,released,a.Control(release=True,powered=False,exhaust_blocked=True),.3)
        self.assertGreater(a.evaluate(p,stopped,a.Control())[1]['pad_force_N'],4000.)
        self.assertEqual(a.evaluate(p,blocked,a.Control(exhaust_blocked=True))[1]['pad_force_N'],0.)

    def test_refinement_and_impossible_inputs(self):
        p=a.Parameters();start=a.initial(p)
        one=self.integrate(p,start,a.Control(release=True),.04,1e-8)
        two=self.integrate(p,start,a.Control(release=True),.04,1e-9)
        np.testing.assert_allclose(one,two,rtol=2e-6,atol=1e-7)
        for kwargs in ({'dead_volume':1e-10},{'gamma':1.},{'supply_area':-1.}):
            with self.assertRaises(ValueError):a.Parameters(**kwargs)
        with self.assertRaises(ValueError):a.Control(powered=1)


if __name__=='__main__':unittest.main()
