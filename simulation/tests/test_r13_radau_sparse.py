import unittest
import numpy as np
from simulation.scripts.r13_radau_sparse import band_indices
from simulation.tests import test_r13_continuous_rotor_contact as fixtures


class DirectSparseTests(unittest.TestCase):
    def test_exact_jacobian_across_states_and_pins(self):
        model,y=fixtures.ContinuousRotorTests().fixture(); rng=np.random.default_rng(1337)
        for pinned in ((),(0,),(0,4)):
            model.pinned=pinned
            for speed in (0.,.01,-.1,2.):
                state=y.copy(); state[:15]+=rng.normal(size=15)*1e-6; state[-3]=speed
                expected=model.jac_reference(0.,state,lambda t:.123).toarray()
                np.testing.assert_array_equal(model.jac(0.,state,lambda t:.123).toarray(),expected)

    def test_cached_structure_is_readonly_and_local(self):
        for n in (6,15,675):
            row,col,slot=band_indices(n)
            np.testing.assert_array_equal(row-col,slot-5)
            self.assertTrue(np.all(row>=0) and np.all(row<n))
            with self.assertRaises(ValueError): row[0]=7

    def test_trajectory_matches_reference_assembly(self):
        model,y=fixtures.ContinuousRotorTests().fixture()
        fast,_=model.step(y,0.,1e-6,lambda t:.1,rtol=1e-8,banded=True)
        model.jac=model.jac_reference
        reference,_=model.step(y,0.,1e-6,lambda t:.1,rtol=1e-8,banded=True)
        np.testing.assert_array_equal(fast,reference)


if __name__=='__main__': unittest.main()
