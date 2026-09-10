import unittest
import numpy as np
from scripts import arrow_mass_solve as a
from experiments import variational_winding as w


class ArrowTests(unittest.TestCase):
    def test_full_matrix_parity_across_mesh_length_and_body_variants(self):
        rng=np.random.default_rng(198)
        for cells in (1,2,8,32,64):
            for length in (.001,.3,16.,24.999):
                for lower,person in ((0.,0.),(80.,0.),(0.,120.)):
                    m=w.Model(cells=cells,dry_mass=40.,lower_mass=lower,person_mass=person);q,v=w.initial(m,length=length,stretch=1.001);q[3:6]=(.2,-.1,.3);matrix=w.mass(m,q);rhs=rng.normal(size=(m.size,3));expected=np.linalg.solve(matrix,rhs);actual=a.solve(matrix,rhs,cells)
                    np.testing.assert_allclose(actual,expected,rtol=1e-9,atol=1e-7);np.testing.assert_allclose(matrix@actual,rhs,rtol=0.,atol=1e-9)

    def test_vector_rhs_and_invalid_block(self):
        m=w.Model(cells=2);q,v=w.initial(m);matrix=w.mass(m,q);rhs=np.ones(m.size);np.testing.assert_allclose(a.solve(matrix,rhs,2),np.linalg.solve(matrix,rhs),atol=1e-10)
        matrix[7,8]+=.001;matrix[8,7]+=.001
        with self.assertRaises(ValueError):a.solve(matrix,rhs,2)


if __name__=='__main__':unittest.main()
