import unittest
import numpy as np
from scripts import implicit_flux_trial as implicit


class ImplicitFluxTests(unittest.TestCase):
    def test_increment_rhs_recovers_direct_face_flux(self):
        rng=np.random.default_rng(25);m=implicit.f.Material();base=rng.normal(size=(8,6))*.02;base[:,0]+=1.1;delta=rng.normal(size=(8,6))*.001;y=base+delta
        full=np.vstack((y[-1],y,y[0]));flux,_=implicit.f.batch_faces(m,full[:,:3],full[:,3:],np.zeros(9));expected=(flux[:-1,:6]-flux[1:,:6])*8;expected[:,3:]/=m.density
        np.testing.assert_allclose(implicit.derivative(m,1.,delta,base).reshape((-1,6)),expected,atol=1e-11,rtol=1e-11)

    def test_exact_jacobian_matches_finite_differences(self):
        rng=np.random.default_rng(37);m=implicit.f.Material()
        for n in (2,5):
            y=rng.normal(size=(n,6))*.02;y[:,0]+=np.where(np.arange(n)%2,1.2,.8);y=y.ravel();exact=implicit.jacobian(m,1.,y).toarray()
            for j in range(len(y)):
                delta=np.zeros_like(y);delta[j]=1e-6
                column=(implicit.derivative(m,1.,y+delta)-implicit.derivative(m,1.,y-delta))/2e-6
                np.testing.assert_allclose(exact[:,j],column,atol=2e-7,rtol=1e-7)

    def test_constant_state_and_budget_guard(self):
        m=implicit.f.Material();g=np.tile([1.01,0.,0.],(8,1));v=np.tile([.2,.1,-.1],(8,1))
        gg,vv,row=implicit.solve(m,1.,g,v,.01)
        np.testing.assert_allclose(gg,g,atol=1e-14);np.testing.assert_allclose(vv,v,atol=1e-14);self.assertLess(row['momentum_residual'],1e-14)
        with self.assertRaises(RuntimeError):implicit.solve(m,1.,g,v,.01,maximum_calls=1)

    def test_dense_derivative_respects_declared_sparse_pattern(self):
        m=implicit.f.Material();n=5;rng=np.random.default_rng(911);y=np.zeros((n,6));y[:,0]=1.1;y[:,1:3]=rng.normal(size=(n,2))*.01;y[:,3:]=rng.normal(size=(n,3))*.1;y=y.ravel();pattern=implicit.sparsity(n).toarray()
        for i in range(len(y)):
            delta=np.zeros(len(y));delta[i]=1e-6;column=(implicit.derivative(m,1.,y+delta)-implicit.derivative(m,1.,y-delta))/2e-6
            np.testing.assert_allclose(column[pattern[:,i]==0],0.,atol=1e-12)

    def test_tolerance_refinement_and_resolved_explicit_limit(self):
        m=implicit.f.Material();n=16;x=(np.arange(n)+.5)/n;g=np.zeros((n,3));g[:,0]=1.01+.001*np.sin(2*np.pi*x);v=np.zeros_like(g);duration=.001
        a=implicit.solve(m,1.,g,v,duration,1e-8);b=implicit.solve(m,1.,g,v,duration,1e-10)
        for i in (0,1):np.testing.assert_allclose(a[i],b[i],atol=1e-9,rtol=0.)
        errors=[]
        for count in (100,200):
            gg=g.copy();vv=v.copy()
            for _ in range(count):gg,vv,_=implicit.f.step(m,0.,1.,gg,vv,duration/count,0.,1.,periodic=True,backend='vectorized')
            errors.append(max(float(np.max(abs(gg-b[0]))),float(np.max(abs(vv-b[1])))))
        self.assertLess(errors[1],errors[0]*.6);self.assertLess(b[2]['momentum_residual'],1e-12);self.assertLess(b[2]['maximum_saved_energy_increase'],1e-10)


if __name__=='__main__':unittest.main()
