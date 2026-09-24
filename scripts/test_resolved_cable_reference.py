import unittest
import numpy as np
from scripts import resolved_cable_reference as reference
from scripts import resolved_cable_kernel as kernel


class Tests(unittest.TestCase):
    def test_discrete_gravity_equilibrium(self):
        for n in (8,16,32,64):
            m,L,masses,y,f=reference.fixture(n)
            dy,row=reference.evaluate(m,L,masses,y,f)
            self.assertLess(max(abs(dy)),1e-7)
            self.assertGreater(min(row['tension']),1.)

    def test_independent_energy_momentum_angular_rates(self):
        m,L,masses,y,f=reference.fixture(8);size=len(y)//2
        y[size:]=np.random.default_rng(24).normal(0,.001,size)
        dy,row=reference.evaluate(m,L,masses,y,f);p=y[:size].reshape(-1,3)
        node_mass=np.full(m.cells+1,m.rho*L/m.cells);node_mass[[0,-1]]/=2;node_mass[[0,-1]]+=masses
        force=node_mass[:,None]*np.array(m.gravity);force[[0,-1]]+=f
        errors=[]
        for dt in (1e-4,5e-5,2.5e-5):
            left=reference.evaluate(m,L,masses,y-dt*dy,f)[1];right=reference.evaluate(m,L,masses,y+dt*dy,f)[1]
            errors.append(abs((right['energy']-left['energy'])/(2*dt)-row['work']))
            np.testing.assert_allclose((right['momentum']-left['momentum'])/(2*dt),force.sum(axis=0),atol=1e-9,rtol=0)
            np.testing.assert_allclose((right['angular_momentum']-left['angular_momentum'])/(2*dt),np.cross(p,force).sum(axis=0),atol=1e-9,rtol=0)
        self.assertLess(max(errors),1e-7)

    def test_true_slack_under_gravity_free_falls_without_tension(self):
        m,L,masses,y,f=reference.fixture(8);size=len(y)//2
        y[:size]=np.column_stack((np.linspace(0,.9*L,9),np.zeros((9,2)))).ravel()
        dy,row=reference.evaluate(m,L,masses,y,np.zeros((2,3)))
        np.testing.assert_array_equal(row['tension'],0.)
        np.testing.assert_allclose(dy[size:].reshape(-1,3),np.tile(m.gravity,(9,1)),atol=1e-14,rtol=0)

    def test_force_continuous_at_taut_slack_boundary(self):
        m,L,masses,y,f=reference.fixture(8,gravity=(0.,0.,0.),traction=(10.,0.,0.),length=1.)
        size=len(y)//2
        for strain in (-1e-8,0.,1e-8):
            y[:size]=np.column_stack((np.linspace(0,1+strain,9),np.zeros((9,2)))).ravel()
            _,row=reference.evaluate(m,L,masses,y,np.zeros((2,3)))
            np.testing.assert_allclose(row['tension'],m.ea*max(strain,0),atol=1e-10,rtol=0)

    def test_negative_mass_refused(self):
        m,L,masses,y,f=reference.fixture(8)
        with self.assertRaises(ValueError):reference.evaluate(m,L,(-1.,.45),y,f)

    def test_compiled_kernel_matches_independent_reference(self):
        rng=np.random.default_rng(2409)
        for n in (8,16):
            for scale in (.995,1.,1.005):
                m,L,added,y,f=reference.fixture(n);size=len(y)//2
                y[:size]*=scale;y[size:]=rng.normal(0,.01,size)
                mass=np.full(n+1,m.rho*L/n);mass[[0,-1]]/=2;mass[[0,-1]]+=added
                dy,row=reference.evaluate(m,L,added,y,f)
                result=kernel.rhs(np.r_[y,0.,np.zeros(3)],mass,L/n,m.ea,np.array(m.gravity),f)
                np.testing.assert_allclose(result[:2*size],dy,atol=2e-9,rtol=1e-11)
                self.assertAlmostEqual(result[-4],row['work'],places=12)

    def test_increment_kernel_matches_physical_state(self):
        m,L,added,y,f=reference.fixture(16);size=len(y)//2
        mass=np.full(17,m.rho*L/16);mass[[0,-1]]/=2;mass[[0,-1]]+=added
        origin=np.r_[y,0.,np.zeros(3)];change=np.zeros_like(origin)
        change[:2*size]=np.random.default_rng(2410).normal(0,1e-5,2*size)
        old=kernel.rhs(origin+change,mass,L/16,m.ea,np.array(m.gravity),f)
        new=kernel.increment_rhs(change,origin,mass,L/16,m.ea,np.array(m.gravity),f)
        np.testing.assert_allclose(new,old,atol=2e-9,rtol=1e-10)

    def test_increment_preserves_sub_coordinate_resolution_extension(self):
        n=8;size=3*(n+1);origin=np.zeros(2*size+4)
        origin[:size]=np.column_stack((2**20+np.arange(n+1)/8,np.zeros((n+1,2)))).ravel()
        z=np.zeros_like(origin);z[3*n]=1e-15
        result=kernel.increment_rhs(z,origin,np.ones(n+1),1/8,10000.,np.zeros(3),np.zeros((2,3)))
        self.assertLess(result[size+3*n],-1e-11)
        self.assertAlmostEqual(result[size+3*n],-8e-11,places=23)
        np.testing.assert_array_equal(origin+z,origin)


if __name__=='__main__':unittest.main()
