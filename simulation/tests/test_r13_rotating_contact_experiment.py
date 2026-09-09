"""Fixed-axis experimental checks; not moving-carrier qualification."""
import unittest
import numpy as np
from simulation.scripts import r13_rotating_implicit_step as model


class RotatingContactExperimentTests(unittest.TestCase):
    def fixture(self):
        angles=np.linspace(-.3,.3,8)
        x=np.column_stack((.0325*np.cos(angles),.0325*np.sin(angles),np.linspace(0.,.003,8)))
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)/(1+40/2.5e6)
        return x,np.zeros_like(x),(rest,np.full(8,.01),.002,2.5e6,1e9,.0325,.2,1e-6,np.zeros_like(x),.01,1e-8)

    def test_exact_fixed_endpoints_and_restart(self):
        x,v,args=self.fixture(); initial=x.copy(); angle=0.; omega=0.
        for _ in range(3): x,v,angle,omega,*_=model.step(x,v,angle,omega,*args,pinned=(0,7))
        saved=(x.copy(),v.copy(),angle,omega)
        for _ in range(3): x,v,angle,omega,*_=model.step(x,v,angle,omega,*args,pinned=(0,7))
        xr,vr,ar,wr=saved
        for _ in range(3): xr,vr,ar,wr,*_=model.step(xr,vr,ar,wr,*args,pinned=(0,7))
        np.testing.assert_array_equal(x[[0,-1]],initial[[0,-1]])
        np.testing.assert_array_equal(v[[0,-1]],np.zeros((2,3)))
        np.testing.assert_array_equal(x,xr); np.testing.assert_array_equal(v,vr)
        self.assertEqual(angle,ar); self.assertEqual(omega,wr)

    def test_invalid_inertia_rejected(self):
        x,v,args=self.fixture()
        for inertia in (0.,-1.,float('nan')):
            with self.assertRaises(ValueError): model.step(x,v,0.,0.,*args[:2],inertia,*args[3:])

    def test_force_only_preserves_all_values(self):
        x,v,args=self.fixture(); rng=np.random.default_rng(13132)
        for _ in range(5):
            delta=rng.normal(size=x.shape)*1e-7; spin=float(rng.normal()*1e-6)
            inputs=(x,delta,spin,args[0],args[4],args[5],args[6],args[7],args[-1])
            expected=model.friction.evaluate(*inputs)[:3]; actual=model.force_values.evaluate(*inputs)
            for first,second in zip(expected,actual): np.testing.assert_array_equal(first,second)


if __name__=='__main__': unittest.main()
