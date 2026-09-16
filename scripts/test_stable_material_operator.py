import unittest
from dataclasses import replace
import numpy as np
from scripts import stable_material_operator as s


class StableOperatorTests(unittest.TestCase):
    def test_same_directional_equations_across_taut_slack_and_flow(self):
        rng=np.random.default_rng(991)
        for ea in (100.,2.5e6):
            for stretch in (.98,1.,1.02):
                m=s.original.compiled.kernel.reference.Model(material=s.original.flux.material_flux.Material(ea,.2))
                for u in (-.2,.2):
                    y=s.original.compiled.kernel.reference.initial(m,speed=u,gradient=(stretch,0.,0.));n=m.cells
                    y[14:14+3*n]+=rng.normal(size=3*n)*.001;y[14+3*n:]+=rng.normal(size=3*n)*.03
                    a,ar=s.evaluate(m,y);b,br=s.original.evaluate(m,y)
                    np.testing.assert_allclose(a,b,atol=2e-7,rtol=1e-10);self.assertAlmostEqual(ar['numerical_energy_defect_rate'],br['numerical_energy_defect_rate'],delta=1e-7)
                    np.testing.assert_array_equal(ar['endpoint_tractions'],br['endpoint_tractions'])

    def test_boundary_clipping_is_preserved(self):
        m=s.original.compiled.kernel.reference.Model();y=s.original.compiled.kernel.reference.initial(m,speed=0.);n=m.cells
        y[14+3*n:]=10.;y[11:14]=-10.
        np.testing.assert_allclose(s.evaluate(m,y)[0],s.original.evaluate(m,y)[0],atol=1e-10,rtol=1e-10)

    def test_two_cell_minimum(self):
        m=replace(s.original.compiled.kernel.reference.Model(),cells=2);y=s.original.compiled.kernel.reference.initial(m,speed=.1)
        np.testing.assert_allclose(s.evaluate(m,y)[0],s.original.evaluate(m,y)[0],atol=1e-10,rtol=1e-10)


if __name__=='__main__':unittest.main()
