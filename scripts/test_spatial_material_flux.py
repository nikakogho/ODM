import unittest
import numpy as np
from scripts import spatial_material_flux as f


class FluxTests(unittest.TestCase):
    def test_vectorized_backend_matches_scalar_for_seeded_spatial_states(self):
        rng=np.random.default_rng(91013);m=f.Material();n=32
        for _ in range(20):
            g=rng.normal(size=(n,3));g/=np.linalg.norm(g,axis=1)[:,None];g*=rng.uniform(.8,1.2,(n,1));v=rng.normal(size=(n,3))*.1
            a=f.step(m,0.,1.,g,v,1e-5,0.,1.,periodic=True)
            b=f.step(m,0.,1.,g,v,1e-5,0.,1.,periodic=True,backend='vectorized')
            for i in (0,1):np.testing.assert_allclose(a[i],b[i],atol=1e-14,rtol=1e-14)
            for key in a[2]:np.testing.assert_allclose(a[2][key],b[2][key],atol=1e-14,rtol=1e-14)

    def test_scalar_limit_recovers_existing_r09_flux(self):
        from simulation.src.odm_sim import r09_slack_cable as scalar
        rng=np.random.default_rng(91011);m=f.Material();old=scalar.Material(m.ea,m.density)
        for _ in range(50):
            left=(float(rng.uniform(.7,1.3)),float(rng.uniform(-1,1)));right=(float(rng.uniform(.7,1.3)),float(rng.uniform(-1,1)));speed=float(rng.uniform(-2,2))
            flux,bound=f.face(m,([left[0],0.,0.],[left[1],0.,0.]),([right[0],0.,0.],[right[1],0.,0.]),speed)
            expected=scalar.face(old,left,right,speed)
            np.testing.assert_allclose(flux[[0,3,6]],[expected['stretch_flux'],expected['momentum_flux'],expected['energy_flux']],atol=1e-12)
            self.assertAlmostEqual(bound,expected['speed'])

    def test_seeded_mixed_slack_taut_entropy_and_momentum(self):
        rng=np.random.default_rng(91012);m=f.Material();n=16
        for _ in range(50):
            g=rng.normal(size=(n,3));g/=np.linalg.norm(g,axis=1)[:,None];g*=rng.uniform(.8,1.2,(n,1));v=rng.normal(size=(n,3))*.1
            before=f.inventory(m,0.,1.,g,v);gg,vv,row=f.step(m,0.,1.,g,v,1e-5,0.,1.,periodic=True);after=f.inventory(m,0.,1.,gg,vv)
            self.assertGreaterEqual(row['numerical_energy_defect'],-1e-12)
            np.testing.assert_allclose(before['momentum'],after['momentum'],atol=1e-14)

    def test_growing_domain_geometric_conservation(self):
        m=f.Material();g=np.tile([.7,.1,.05],(16,1));v=np.tile([.2,-.1,.3],(16,1));a=0.;b=1.;before=f.inventory(m,a,b,g,v)
        gg,vv,row=f.step(m,a,b,g,v,.001,-.001,1.,left=(g[0],v[0]),right=(g[-1],v[-1]))
        np.testing.assert_allclose(gg,g,atol=1e-15);np.testing.assert_allclose(vv,v,atol=1e-15)
        after=f.inventory(m,-.001,1.,gg,vv)
        np.testing.assert_allclose(after['momentum']-before['momentum'],row['momentum_input'],atol=1e-15)
        self.assertAlmostEqual(after['mass']-before['mass'],row['mass_input']);self.assertLess(abs(row['numerical_energy_defect']),1e-14)

    def test_slack_transverse_translation_refines_without_growth(self):
        errors=[];m=f.Material()
        for n in (16,32,64):
            x=(np.arange(n)+.5)/n;g=np.column_stack((np.full(n,.7),.05*np.sin(2*np.pi*x),.03*np.cos(2*np.pi*x)));v=np.zeros_like(g);a=0.;b=1.;time=0.
            while time<.1-1e-14:
                dt=min(.4/n,.1-time);g,v,row=f.step(m,a,b,g,v,dt,a-dt,b-dt,periodic=True);a-=dt;b-=dt;time+=dt
            exact=np.column_stack((np.full(n,.7),.05*np.sin(2*np.pi*(x-.1)),.03*np.cos(2*np.pi*(x-.1))))
            errors.append(float(np.max(abs(g-exact))));self.assertLessEqual(max(abs(g[:,1])),.05);np.testing.assert_allclose(v,0.,atol=1e-15)
        self.assertLess(errors[1],errors[0]*.7);self.assertLess(errors[2],errors[1]*.7)

    def test_taut_periodic_momentum_energy_and_rotation(self):
        m=f.Material();n=16;x=(np.arange(n)+.5)/n;g=np.column_stack((1.01+.001*np.sin(2*np.pi*x),np.zeros(n),np.zeros(n)));v=np.column_stack((.01*np.cos(2*np.pi*x),np.zeros(n),np.zeros(n)))
        gg,vv,row=f.step(m,0.,1.,g,v,1e-4,0.,1.,periodic=True)
        before=f.inventory(m,0.,1.,g,v);after=f.inventory(m,0.,1.,gg,vv)
        np.testing.assert_allclose(before['momentum'],after['momentum'],atol=1e-15);self.assertGreaterEqual(row['numerical_energy_defect'],-1e-14)
        rotation=np.array([[0.,-1.,0.],[1.,0.,0.],[0.,0.,1.]])
        rg,rv,rr=f.step(m,0.,1.,g@rotation.T,v@rotation.T,1e-4,0.,1.,periodic=True)
        np.testing.assert_allclose(rg,gg@rotation.T,atol=1e-15);np.testing.assert_allclose(rv,vv@rotation.T,atol=1e-15)
        self.assertAlmostEqual(rr['numerical_energy_defect'],row['numerical_energy_defect'])


if __name__=='__main__':unittest.main()
