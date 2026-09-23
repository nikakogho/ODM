import unittest
import numpy as np
from scripts.curved_cable_equilibrium_oracle import sample


class Tests(unittest.TestCase):
    def test_vertical_exact_average(self):
        out=sample(2.5e6,.015,1.,16,[0,1000,0],[0,-9.81,0])
        centers=(np.arange(16)+.5)/16
        np.testing.assert_allclose(out['gradients'][:,1],1+(1000+.015*9.81*centers)/2.5e6,rtol=0,atol=5e-16)
        np.testing.assert_array_equal(out['gradients'][:,[0,2]],0.)

    def test_zero_gravity_straight(self):
        p=np.array([30.,40.,120.]);g=p/130+p/10000
        out=sample(10000.,.2,3.,8,p,[0,0,0])
        np.testing.assert_allclose(out['positions'][-1],3*g,rtol=0,atol=1e-15)

    def test_local_and_global_force_balance(self):
        for n in (4,8,16,32,64):
            out=sample(10000.,.2,3.,n,[10,-2,4],[0,-9.81,0])
            p=out['face_tractions'];weight=np.array([0,-9.81,0])*.2
            np.testing.assert_allclose(np.diff(p,axis=0)/(3/n)+weight,0,atol=2e-14,rtol=0)
            np.testing.assert_allclose(p[-1]-p[0]+3*weight,0,atol=1e-14,rtol=0)

    def test_rotation_covariance(self):
        q=np.array([[0.,0.,1.],[1.,0.,0.],[0.,1.,0.]])
        p=np.array([10.,-2.,4.]);g=np.array([0.,-9.81,0.])
        a=sample(10000.,.2,3.,16,p,g)
        b=sample(10000.,.2,3.,16,q@p,q@g)
        for field in ('positions','gradients','face_tractions'):
            np.testing.assert_allclose(b[field],a[field]@q.T,atol=1e-14,rtol=0)

    def test_quadrature_and_mesh_endpoint_agreement(self):
        results=[sample(10000.,.2,3.,n,[1,-2,1],[0,-9.81,0],order) for n in (8,16,32) for order in (16,32)]
        for out in results:
            np.testing.assert_allclose(out['positions'][-1],results[-1]['positions'][-1],atol=1e-13,rtol=0)
        # A curved cable's endpoint chord is shorter than its material arc.
        self.assertLess(np.linalg.norm(results[-1]['positions'][-1]),3.)

    def test_invalid_and_zero_tension_crossing(self):
        for p,g in (([0,-1,0],[0,-9.81,0]),([0,0,0],[0,0,0]),([np.nan,0,0],[0,0,0])):
            with self.assertRaises(ValueError):sample(10000.,.2,3.,8,p,g)
        for key,value in (('ea',0),('density',True),('length',float('inf')),('cells',True),('order',65)):
            args=dict(ea=10000.,density=.2,length=3.,cells=8,traction=[1,2,3],gravity=[0,-9.81,0])
            args[key]=value
            with self.assertRaises(ValueError):sample(**args)

    def test_taut_continuum_can_have_apparently_slack_coarse_averages(self):
        out=sample(10000.,.2,3.,8,[1,-2,1],[0,-9.81,0])
        self.assertGreater(out['minimum_tension_N'],1.)
        self.assertLess(min(np.linalg.norm(out['gradients'],axis=1)),1.)
        # Do not normalize these averages: doing so would change endpoint geometry.
        np.testing.assert_allclose(out['positions'][-1],3/8*out['gradients'].sum(axis=0),atol=1e-15,rtol=0)


if __name__=='__main__':unittest.main()
