"""Independent free-body mass/RHS checks for the actual owned direct package."""
from dataclasses import replace
import unittest
import numpy as np
from scripts import n04_model as a,n09_direct_package as package
from experiments import variational_compiled as compiled


class Tests(unittest.TestCase):
    def test_person_guide_helix_carriage_free_pose_reference_parity(self):
        model,_,s,_=a.build(package.reference(8));m=model.mechanical
        q=np.asarray(s.drive.q).copy();q[3:6]+=[.07,-.05,.03];q[m.size-5:m.size-2]=[-.03,.02,.06]
        v=np.random.default_rng(90331).normal(0,.02,m.size);f=np.random.default_rng(90332).normal(0,.1,m.size)
        ref=a.w.evaluate(m,q,v,f);fast,M=compiled.evaluate_raw(compiled.parameters(m),q,v,f)
        np.testing.assert_allclose(M,ref['mass'],atol=1e-10,rtol=1e-10)
        np.testing.assert_allclose(fast,ref['acceleration'],atol=2e-7,rtol=2e-8)
        self.assertAlmostEqual(.5*v@M@v,a.w.kinetic(m,q,v),places=10)

    def test_gravity_is_the_only_total_external_wrench(self):
        model,_,s,report=a.build(package.reference(8));m=model.mechanical;q=np.asarray(s.drive.q).copy()
        q[3:6]+=[.1,.05,-.08];q[m.size-5:m.size-2]=[-.07,.03,.02]
        ref=a.w.evaluate(m,q,np.zeros(m.size));canonical=ref['mass']@ref['acceleration']
        groups=[(0,3),(m.size-8,m.size-5)]
        P=np.zeros(3);H=np.zeros(3)
        for linear,rotational in groups:
            p=canonical[linear:linear+3];P+=p;H+=np.cross(q[linear:linear+3],p)
            J=a.w.rotation(q[rotational:rotational+3])[1];H+=np.linalg.solve(J.T,canonical[rotational:rotational+3])
        for i in range(m.cells):
            k=7+3*i;p=canonical[k:k+3];P+=p;H+=np.cross(q[k:k+3],p)
        gravity=np.asarray(m.gravity);mass=report['total_mass_kg']
        base=a.w.potential(replace(m,gravity=(0.,0.,0.)),q)
        first=np.array([base-a.w.potential(replace(m,gravity=tuple(np.eye(3)[i])),q) for i in range(3)])
        np.testing.assert_allclose(P,mass*gravity,atol=2e-6,rtol=1e-10)
        np.testing.assert_allclose(H,np.cross(first,gravity),atol=2e-6,rtol=1e-10)


if __name__=='__main__':unittest.main()
