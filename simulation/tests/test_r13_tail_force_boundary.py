import unittest
import numpy as np
from simulation.scripts.r13_radau_rotor import Model


class TailForceTests(unittest.TestCase):
    def fixture(self,forces=None,pinned=()):
        x=np.array([[2.,0.,0.],[2.,0.,1.]])
        model=Model(np.ones(1),np.array([1.,2.]),external_forces=forces,pinned=pinned)
        return model,np.r_[x.ravel(),np.zeros(10)]

    def test_constant_force_reservoir_and_translation(self):
        forces=np.array([[3.,0.,0.],[6.,0.,0.]])
        model,y=self.fixture(forces); e0=model.energy(y)
        final,_=model.step(y,0.,.001,lambda t:0.,rtol=1e-9)
        np.testing.assert_allclose(final[[0,3]]-y[[0,3]],.5*3*.001**2,rtol=1e-8,atol=1e-15)
        np.testing.assert_allclose(final[[6,9]],3*.001,rtol=1e-10)
        self.assertLess(abs(model.energy(final)-e0),1e-12)
        # Force is supplied continuously; it is not an initial preload label.
        np.testing.assert_array_equal(model.rhs(0.,y,lambda t:0.)[[6,9]],[3.,3.])

    def test_forces_are_copied_readonly_and_validated(self):
        forces=np.ones((2,3)); model,_=self.fixture(forces); forces[:]=0
        np.testing.assert_array_equal(model.external_forces,np.ones((2,3)))
        with self.assertRaises(ValueError): model.external_forces[0,0]=0
        for bad in (np.ones(3),np.full((2,3),float('nan'))):
            with self.assertRaises(ValueError): self.fixture(bad)

    def test_zero_force_equivalence_and_pins(self):
        original,y=self.fixture(pinned=(0,1)); explicit,_=self.fixture(np.zeros((2,3)),pinned=(0,1))
        a,_=original.step(y,0.,.001,lambda t:.1); b,_=explicit.step(y,0.,.001,lambda t:.1)
        np.testing.assert_array_equal(a,b)
        loaded,_=self.fixture(np.ones((2,3)),pinned=(0,1))
        c,_=loaded.step(y,0.,.001,lambda t:.1)
        np.testing.assert_array_equal(a,c)

    def test_force_does_not_change_jacobian_or_restart(self):
        original,y=self.fixture(); model,_=self.fixture(np.array([[3.,0.,0.],[6.,0.,0.]]))
        np.testing.assert_array_equal(original.jac(0.,y,lambda t:0.).toarray(),model.jac(0.,y,lambda t:0.).toarray())
        first,_=model.step(y,0.,.001,lambda t:0.)
        a,_=model.step(first,.001,.001,lambda t:0.); b,_=model.step(first.copy(),.001,.001,lambda t:0.)
        np.testing.assert_array_equal(a,b)

    def test_initial_load_balance_distinguishes_preload_from_force_jump(self):
        model,y=self.fixture(np.array([[3.,0.,0.],[6.,0.,0.]]),pinned=(0,))
        self.assertEqual(model.initial_force_residual(y[:6].reshape(2,3)),6.)
        model=Model(np.ones(1),np.ones(2),ea=1000.,pinned=(0,),external_forces=np.array([[0.,0.,0.],[0.,0.,40.]]))
        self.assertLess(model.initial_force_residual(np.array([[2.,0.,0.],[2.,0.,1.04]])),1e-10)


if __name__=='__main__': unittest.main()
