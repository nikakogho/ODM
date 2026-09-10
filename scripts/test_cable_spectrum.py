import unittest
from dataclasses import replace
import numpy as np
from scripts import cable_spectrum as c
from experiments import variational_winding as w


class SpectrumTests(unittest.TestCase):
    def test_analytical_tangent_matches_independent_potential_derivative(self):
        m=w.Model(cells=2);q,v=w.initial(m,stretch=1.01);indices=[6,*range(7,13)];exact=c.stiffness(m,q)
        def gradient(q):
            result=[]
            for index in indices:
                z=q.astype(complex);z[index]+=1e-25j;result.append(w.potential(m,z).imag/1e-25)
            return np.array(result)
        numeric=np.zeros_like(exact)
        for k,index in enumerate(indices):
            delta=np.zeros(m.size);delta[index]=1e-6;numeric[:,k]=(gradient(q+delta)-gradient(q-delta))/2e-6
        np.testing.assert_allclose(exact,numeric,rtol=1e-7,atol=1e-5)

    def test_frequency_scales_as_square_root_of_stiffness(self):
        m=w.Model(cells=4);a=c.spectrum(m,1.);b=c.spectrum(replace(m,ea=4*m.ea),1.);self.assertAlmostEqual(b['omega_max_rad_s']/a['omega_max_rad_s'],2.,places=12)

    def test_slack_spectrum_is_not_falsely_qualified(self):
        m=w.Model();q,v=w.initial(m,stretch=.99)
        with self.assertRaises(ValueError):c.stiffness(m,q)


if __name__=='__main__':unittest.main()
