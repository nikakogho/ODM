import unittest
import numpy as np
from scripts import sparse_winding_mass as s
from experiments import variational_winding as w


class SparseMassTests(unittest.TestCase):
    def test_matrix_and_directional_derivative_match_dense_reference(self):
        rng=np.random.default_rng(610)
        for cells in (1,2,8,32,64):
            for lower,person in ((0.,0.),(80.,0.),(0.,120.),(80.,120.)):
                m=w.Model(cells=cells,dry_mass=40.,lower_mass=lower,person_mass=person,drum_center=(.1,-.1,.05),outlet=(.04,.1,-.03));q,v=w.initial(m,stretch=1.001);q[3:6]=(.2,-.1,.1);v[:]=rng.normal(0,.1,m.size)
                if person:q[m.size-5:m.size-2]=(.1,.2,.3)
                if lower:q[7+3*cells:10+3*cells]=(-.2,.1,.2)
                np.testing.assert_allclose(s.mass(m,q),w.mass(m,q),rtol=1e-12,atol=1e-11)
                z=q.astype(complex)+1e-25j*v;np.testing.assert_allclose(s.mass(m,z).imag/1e-25,w.mass(m,z).imag/1e-25,rtol=1e-10,atol=1e-10)

    def test_matrix_matches_independent_kinetic_integral(self):
        rng=np.random.default_rng(62)
        for length in (.001,.3,16.,24.999):
            m=w.Model(cells=8,dry_mass=40.,person_mass=120.);q,v=w.initial(m,length=length);v[:]=rng.normal(0,.1,m.size)
            self.assertAlmostEqual(float(.5*v@s.mass(m,q)@v),float(w.kinetic(m,q,v)),places=10)


if __name__=='__main__':unittest.main()
