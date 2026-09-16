import unittest
import numpy as np
from scripts import impedance_flux_candidate as c


class ImpedanceFluxTests(unittest.TestCase):
    def test_uniform_state(self):
        m=c.material_flux.Material(2.5e6,.015)
        y=np.tile([1.001,0,0,.1,.2,.3],(8,1))
        np.testing.assert_array_equal(c.derivative(m,1.,y.ravel()),np.zeros(y.size))

    def test_random_passivity_and_momentum(self):
        rng=np.random.default_rng(8841);m=c.material_flux.Material(234.,.2)
        for i in range(100):
            g=rng.normal(size=(8,3));g*=rng.uniform(.5,1.5,(8,1))/np.linalg.norm(g,axis=1)[:,None]
            y=np.column_stack((g,rng.normal(size=(8,3))))
            dy,r=c.derivative(m,2.,y.ravel(),report=True)
            self.assertGreaterEqual(r['numerical_dissipation_rate'],0)
            self.assertLess(abs(r['energy_rate']+r['numerical_dissipation_rate']),1e-8*max(1,r['numerical_dissipation_rate']))
            self.assertLess(max(abs(np.asarray(r['momentum_rate']))),1e-10)

    def test_rotation_covariance(self):
        rng=np.random.default_rng(13);q,_=np.linalg.qr(rng.normal(size=(3,3)))
        y=rng.normal(size=(12,6));m=c.material_flux.Material()
        rotate=lambda a:np.column_stack((a[:,:3]@q,a[:,3:]@q))
        expected=rotate(c.derivative(m,1.,y.ravel()).reshape(-1,6))
        actual=c.derivative(m,1.,rotate(y).ravel()).reshape(-1,6)
        np.testing.assert_allclose(actual,expected,rtol=1e-12,atol=1e-10)

    def test_axial_taut_limit_matches_rusanov(self):
        m=c.material_flux.Material();g=np.array([[1.01,0,0],[1.03,0,0]])
        dv=np.array([[.2,0,0]]);inv,direct,_=c.corrections(m,g[:1],g[1:],dv)
        speed=np.sqrt(m.ea/m.density)
        np.testing.assert_allclose(inv,speed*(g[1:]-g[:1]),atol=1e-12)
        np.testing.assert_allclose(direct,m.density*speed*dv,atol=1e-12)

    def test_transverse_linear_mode_uses_transverse_speed(self):
        m=c.material_flux.Material(2.5e6,.015);n=32;length=2.;theta=2*np.pi/n;h=length/n
        speed=np.sqrt(m.ea*(1-1/1.01)/m.density);a=1e-8;x=np.arange(n)*theta
        y=np.zeros((n,6));y[:,0]=1.01;y[:,1]=a*np.cos(x);y[:,4]=-speed*y[:,1]
        dy=c.derivative(m,length,y.ravel()).reshape(n,6)
        expected=a*(-speed*(1-np.cos(theta))/h*np.cos(x)+speed*np.sin(theta)/h*np.sin(x))
        np.testing.assert_allclose(dy[:,1],expected,rtol=1e-8,atol=1e-12)

    def test_increment_matches_direct(self):
        m=c.material_flux.Material();base=np.tile([1.01,0,0,0,0,0],(8,1)).ravel();delta=np.random.default_rng(4).normal(size=48)*1e-5
        np.testing.assert_allclose(c.derivative(m,1.,delta,base),c.derivative(m,1.,base+delta),rtol=1e-8,atol=1e-12)

    def test_antiparallel_and_slack_finite(self):
        m=c.material_flux.Material();y=np.array([[.8,0,0,.2,0,0],[-.8,0,0,-.1,0,0]])
        d,r=c.derivative(m,1.,y.ravel(),report=True)
        self.assertTrue(np.all(np.isfinite(d)));self.assertLessEqual(r['energy_rate'],0)

    def test_mixed_slack_face_keeps_bounded_longitudinal_impedance(self):
        m=c.material_flux.Material(100.,.2);left=np.array([[1.01,0,0]]);right=np.array([[.98,0,0]])
        inverse,direct,defect=c.corrections(m,left,right,np.zeros((1,3)))
        expected=-m.ea*.01/(m.density*np.sqrt(m.ea/m.density))
        self.assertAlmostEqual(inverse[0,0],expected,places=12)
        self.assertGreater(defect[0],0);np.testing.assert_array_equal(direct,np.zeros((1,3)))

    def test_invalid_inputs(self):
        m=c.material_flux.Material();y=np.tile([1.01,0,0,0,0,0],2)
        for length in (0,-1,float('nan'),True):
            with self.assertRaises(ValueError):c.derivative(m,length,y)
        for z in ([1],np.full(12,np.nan),np.zeros(12)):
            with self.assertRaises(ValueError):c.derivative(m,1.,z)


if __name__=='__main__':unittest.main()
