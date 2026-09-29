import unittest
import numpy as np
from scripts import n08_fixed_material as f
from experiments import variational_winding as w
from scripts import resolved_cable_reference as oracle


class Tests(unittest.TestCase):
    def test_mass_totals_and_dense_solve(self):
        d,o=f.inertia(8,8.,.015,(164.,.8));M=f.matrix(d,o)
        self.assertAlmostEqual(M.sum(),164.8+.12)
        rhs=np.random.default_rng(29).normal(size=(9,3))
        np.testing.assert_allclose(f.solve_mass(d,o,rhs,False),np.linalg.solve(M,rhs),rtol=1e-13,atol=1e-11)
        expected=np.zeros_like(rhs);expected[:-1]=np.linalg.solve(M[:-1,:-1],rhs[:-1])
        np.testing.assert_allclose(f.solve_mass(d,o,rhs,True),expected,rtol=1e-13,atol=1e-11)

    def test_matches_variational_locked_material_inertia(self):
        for n in (1,4,8):
            model=w.Model(cells=n,total_length=20.,dry_mass=164.,hook_mass=.8,outlet=(0.,0.,0.))
            q,v=w.initial(model,length=8.);indices=[0,1,2,*range(7,7+3*n)]
            actual=w.mass(model,q)[np.ix_(indices,indices)]
            d,o=f.inertia(n,8.,model.density,(164.+model.density*12,.8))
            np.testing.assert_allclose(actual,np.kron(f.matrix(d,o),np.eye(3)),atol=1e-12,rtol=0.)

    def test_equilibrium_and_energy_rate_with_clipped_passive_damping(self):
        n=8;L=8.;rho=.015;ea=250000.;g=np.array([0.,-9.81,0.]);added=(164.,.8)
        d,o=f.inertia(n,L,rho,added);p,t=f.equilibrium(n,L,ea,rho,g,(300.,-100.,50.));size=p.size
        origin=np.r_[p.ravel(),np.zeros(size+8)];force=np.vstack((-t[0]-(added[0]+rho*L/(2*n))*g,t[-1]-(added[1]+rho*L/(2*n))*g))
        derivative,E,T,ports=f.evaluate(np.zeros_like(origin),origin,d,o,L/n,ea,0.,g,force,False)
        self.assertLess(max(abs(derivative[:2*size])),1e-6)
        origin[size:2*size]=np.random.default_rng(30).normal(0,.01,size)
        derivative,E,T,ports=f.evaluate(np.zeros_like(origin),origin,d,o,L/n,ea,20.,g,force,False)
        eps=1e-7;plus=f.evaluate(eps*derivative,origin,d,o,L/n,ea,20.,g,force,False)[1];minus=f.evaluate(-eps*derivative,origin,d,o,L/n,ea,20.,g,force,False)[1]
        self.assertGreaterEqual(derivative[-7],0.)
        self.assertAlmostEqual((plus-minus)/(2*eps),derivative[-8]-derivative[-7],delta=1e-4)

    def test_slack_has_no_compression_or_damping_force(self):
        n=4;d,o=f.inertia(n,8.,.015,(164.,.8));p=np.column_stack((np.linspace(0,7.9,n+1),np.zeros((n+1,2))));size=p.size
        origin=np.r_[p.ravel(),np.zeros(size+8)];origin[size:2*size]=.01
        dy,E,T,ports=f.evaluate(np.zeros_like(origin),origin,d,o,2.,250000.,20.,np.zeros(3),np.zeros((2,3)),False)
        np.testing.assert_array_equal(T,0.);self.assertEqual(dy[-7],0.)

    def test_independent_nodal_forces_before_inertia_solve(self):
        rng=np.random.default_rng(2909)
        for n in (4,8):
            model,L,added,y,external=oracle.fixture(n);size=len(y)//2
            for scale in (.98,1.,1.02):
                actual=y.copy();actual[:size]*=scale;actual[size:]=rng.normal(0,.01,size)
                reference,row=oracle.evaluate(model,L,added,actual,external)
                lumped=np.full(n+1,model.rho*L/n);lumped[[0,-1]]/=2;lumped[[0,-1]]+=added
                expected=lumped[:,None]*reference[size:].reshape(n+1,3)
                d,o=f.inertia(n,L,model.rho,added);origin=np.r_[actual,np.zeros(8)]
                result=f.evaluate(np.zeros_like(origin),origin,d,o,L/n,model.ea,0.,np.array(model.gravity),external,False)
                np.testing.assert_allclose(f.matrix(d,o)@result[0][size:2*size].reshape(n+1,3),expected,atol=2e-9,rtol=1e-11)

    def test_rotation_covariance_and_body_port_force_balance(self):
        n=4;L=8.;rho=.015;added=(164.,.8);d,o=f.inertia(n,L,rho,added);M=f.matrix(d,o);g=np.array([0.,-9.81,0.])
        p,tau=f.equilibrium(n,L,250000.,rho,g,(300.,-100.,50.));v=np.random.default_rng(9).normal(0,.01,p.shape);external=np.array([[10.,20.,30.],[-2.,3.,4.]])
        size=p.size;origin=np.r_[p.ravel(),v.ravel(),np.zeros(8)]
        derivative,E,T,ports=f.evaluate(np.zeros_like(origin),origin,d,o,L/n,250000.,20.,g,external,False)
        acc=derivative[size:2*size].reshape(n+1,3)
        np.testing.assert_allclose(ports+external,np.array(added)[:,None]*(acc[[0,-1]]-g),atol=1e-10)
        Q=w.rotation(np.array([.3,-.4,.2]))[0];rotated=np.r_[(p@Q.T).ravel(),(v@Q.T).ravel(),np.zeros(8)]
        actual=f.evaluate(np.zeros_like(origin),rotated,d,o,L/n,250000.,20.,Q@g,external@Q.T,False)
        self.assertAlmostEqual(E,actual[1],places=8)
        np.testing.assert_allclose(actual[3],ports@Q.T,atol=2e-8,rtol=0.)

    def test_clipped_unloading_is_passive_not_compressive(self):
        d,o=f.inertia(1,1.,.015,(164.,.8));origin=np.zeros(20);origin[3]=1.00001;origin[9]=-1.
        dy,E,T,ports=f.evaluate(np.zeros_like(origin),origin,d,o,1.,250000.,20.,np.zeros(3),np.zeros((2,3)),False)
        self.assertEqual(T[0],0.);self.assertGreater(dy[-7],2.49)
        np.testing.assert_array_equal(ports,0.)



if __name__=='__main__':unittest.main()
