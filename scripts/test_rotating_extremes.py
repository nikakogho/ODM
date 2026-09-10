"""Algebraic extreme-input checks, not a full-duty trajectory qualification."""
import unittest
import numpy as np
from experiments import variational_winding as w


class ExtremeTests(unittest.TestCase):
    def test_mass_matrix_and_inventory_across_resolutions_and_lengths(self):
        rng=np.random.default_rng(1234)
        for cells in (1,2,8,32,64):
            for length in (.001,.1,1.,16.,24.999):
                with self.subTest(cells=cells,length=length):
                    m=w.Model(cells=cells,dry_mass=40.,person_mass=120.);q,v=w.initial(m,length=length)
                    q[3:6]=(.1,.2,-.1);q[-5:-2]=(-.2,.1,.05);v[:]=rng.normal(0,.1,m.size)
                    matrix=w.mass(m,q);np.linalg.cholesky(matrix)
                    self.assertAlmostEqual(float(w.kinetic(m,q,v)),float(.5*v@matrix@v),delta=1e-8)
                    shift=np.array((.3,-.2,.1));delta=np.zeros(m.size);delta[:3]=shift;delta[-8:-5]=shift
                    for i in range(cells):delta[7+3*i:10+3*i]=shift
                    expected=(m.dry_mass+m.person_mass+m.hook_mass+m.density*m.total_length)*float(shift@shift)
                    self.assertAlmostEqual(float(delta@matrix@delta),expected,delta=1e-8)

    def test_rotation_chart_boundary_is_explicit(self):
        m=w.Model(person_mass=120.);q,v=w.initial(m)
        for index in (3,m.size-5):
            a=q.copy();a[index]=np.pi-1e-5;w.validate(m,a,v);np.linalg.cholesky(w.mass(m,a))
            a[index]=np.pi
            with self.assertRaises(ValueError):w.validate(m,a,v)


if __name__=='__main__':unittest.main()
