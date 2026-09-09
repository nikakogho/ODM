import unittest
import numpy as np
from simulation.scripts.r13_translating_carrier import evaluate,step
from simulation.scripts.r13_translating_jacobian import jacobian
from simulation.tests import test_r13_translating_carrier as carrier_tests
from simulation.tests import test_r13_continuous_rotor_contact as continuous


class TranslatingJacobianTests(unittest.TestCase):
    def test_all_local_and_global_columns_match_separate_differences(self):
        for fixed_carrier in (False,True):
            for pins in ((),(0,)):
                model,y=continuous.ContinuousRotorTests().fixture(); x,v,w=model.unpack(y); count=len(x); n=x.size
                pinned=np.zeros(count,dtype=bool); pinned[list(pins)]=True; v=v.copy(); v[pinned]=0.
                inverse=1/model.mass.copy(); inverse[pinned]=0.; body_inverse=0. if fixed_carrier else .5
                rho=np.full(count,.01); z=np.r_[v.ravel(),np.random.default_rng(11).normal(size=n)*1e-4,.03,model.radius*w,-.02,.01]
                def fun(a):
                    return evaluate(a,x,v,np.array([.001,-.002,0.]),np.zeros(3),model.rest,model.mass,inverse,body_inverse,model.inertia,
                        model.ea,model.stiffness,model.radius,model.mu,model.external_forces,np.array([.1,-.2,.3]),pinned,rho,1e-7,.1,w)
                actual=jacobian(fun,z,model.mass,pinned,body_inverse,model.radius,model.inertia).toarray(); reference=np.zeros_like(actual)
                for column in range(len(z)):
                    h=1e-7*(1+abs(z[column])); plus=z.copy(); minus=z.copy(); plus[column]+=h; minus[column]-=h
                    reference[:,column]=(fun(plus)[0]-fun(minus)[0])/(2*h)
                np.testing.assert_allclose(actual,reference,rtol=3e-5,atol=3e-7)
                np.testing.assert_allclose(actual[-4:],reference[-4:],rtol=3e-5,atol=1e-8)

    def test_banded_and_dense_physical_solutions_agree(self):
        for pins in ((),(0,1)):
            model,state=carrier_tests.TranslatingCarrierTests().fixture(pins)
            for fixed_carrier in (False,True):
                dense=step(model,state,2.,1e-4,torque=.1,fixed_carrier=fixed_carrier)
                banded=step(model,state,2.,1e-4,torque=.1,fixed_carrier=fixed_carrier,solver='banded')
                np.testing.assert_allclose(banded['state'].velocity,dense['state'].velocity,atol=1e-8,rtol=0)
                np.testing.assert_allclose(banded['state'].carrier_velocity,dense['state'].carrier_velocity,atol=1e-9,rtol=0)
                self.assertAlmostEqual(banded['state'].omega,dense['state'].omega,places=7)
                self.assertLess(abs(banded['energy_defect_J']),1e-9)


if __name__=='__main__': unittest.main()
