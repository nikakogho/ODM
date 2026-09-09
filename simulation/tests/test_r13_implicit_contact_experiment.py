"""Small independent gates for an experimental solver, not an integration seal."""
import unittest
import numpy as np
from simulation.scripts import probe_r13_implicit_penalty as solver
from simulation.src.odm_sim import r13_penalty_contact as contact


class ImplicitContactExperimentTests(unittest.TestCase):
    def fixture(self):
        x=np.array([[.1,0.,0.],[1.1001,0.,0.]])
        v=np.array([[0.,.001,0.],[0.,-.002,0.]])
        mass=np.array([.1,.2]); rest=np.array([1.])
        args=(rest,mass,2.5e6,1e9,.0325,0.,1e-6,np.zeros_like(x),1e-6)
        return x,v,args

    def test_midpoint_energy_work_and_linear_momentum(self):
        x,v,args=self.fixture(); mass=args[1]
        energy=lambda p,w: .5*np.sum(mass[:,None]*w*w)+sum(contact.evaluate(p,args[0],args[2],args[3],args[4])[1:3])
        initial=energy(x,v); momentum=np.sum(mass[:,None]*v,axis=0); quadrature=0.
        for _ in range(12):
            x,v,heat,loss,q,res,*_=solver.step(x,v,*args,theta=.5)
            quadrature+=q
            self.assertEqual(heat,0.); self.assertEqual(loss,0.); self.assertLess(res,1e-5)
        np.testing.assert_allclose(np.sum(mass[:,None]*v,axis=0),momentum,atol=1e-13,rtol=0)
        self.assertLess(abs(energy(x,v)-initial-quadrature),1e-11)

    def test_contact_restart_exact_and_inputs_unchanged(self):
        x=np.array([[.032,-.01,0.],[.032,.01,0.]])
        v=np.array([[0.,.1,0.],[0.,.1,0.]])
        args=(np.array([.01999]),np.array([.01,.01]),2.5e6,1e9,.0325,.2,1e-6,np.zeros_like(x),1e-8)
        original=(x.copy(),v.copy())
        saved=solver.step(x,v,*args,theta=.5)[:2]
        np.testing.assert_array_equal(x,original[0]); np.testing.assert_array_equal(v,original[1])
        first=solver.step(*saved,*args,theta=.5)
        second=solver.step(saved[0].copy(),saved[1].copy(),*args,theta=.5)
        for a,b in zip(first,second): np.testing.assert_array_equal(a,b)
        self.assertGreaterEqual(first[2],0.)

    def test_invalid_theta_rejected(self):
        x,v,args=self.fixture()
        for theta in (.49,1.01,float('nan'),float('inf')):
            with self.assertRaises(ValueError): solver.step(x,v,*args,theta=theta)

    def test_moving_pin_rejected(self):
        x,v,args=self.fixture()
        with self.assertRaisesRegex(ValueError,'zero initial velocity'): solver.step(x,v,*args,pinned=(0,),theta=.5)

    def test_bad_time_rejected(self):
        x,v,args=self.fixture()
        for dt in (0.,-1.,float('nan'),float('inf')):
            with self.assertRaises(ValueError): solver.step(x,v,*args[:-1],dt,theta=.5)

    def test_invalid_force_tolerance_rejected(self):
        x,v,args=self.fixture()
        for tolerance in (0.,-1.,float('nan'),float('inf')):
            with self.assertRaises(ValueError): solver.step(x,v,*args,force_tolerance=tolerance)


if __name__=='__main__': unittest.main()
