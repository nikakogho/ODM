import unittest
import numpy as np
from scripts import spatial_material_flux as f


class IncrementLawTests(unittest.TestCase):
    def test_sub_ulp_axial_increment_remains_in_stress(self):
        m=f.Material(ea=2.5e6,density=.015);base=np.array([[1.000001,0.,0.]]);inc=np.array([[1e-17,0.,0.]])
        self.assertTrue(np.array_equal(base+inc,base))
        stress=f.batch_law(m,base+inc,(base,inc))[0][0,0]
        self.assertAlmostEqual(stress,m.ea*((base[0,0]-1)+inc[0,0]),places=14)
        self.assertGreater(stress,f.batch_law(m,base)[0][0,0])

    def test_general_3d_law_and_flux_parity(self):
        rng=np.random.default_rng(27);m=f.Material(ea=2.5e6,density=.015)
        for _ in range(30):
            base=rng.normal(size=(8,3));base/=np.linalg.norm(base,axis=1)[:,None];base*=rng.uniform(.8,1.1,(8,1));inc=rng.normal(0,.001,(8,3));g=base+inc;v=rng.normal(size=(8,3));speeds=rng.normal(size=7)
            for a,b in zip(f.batch_law(m,g),f.batch_law(m,g,(base,inc))):np.testing.assert_allclose(a,b,rtol=1e-10,atol=2e-9)
            np.testing.assert_allclose(f.batch_faces(m,g,v,speeds)[0],f.batch_faces(m,g,v,speeds,(base,inc))[0],rtol=1e-10,atol=2e-9)

    def test_inconsistent_parts_rejected(self):
        with self.assertRaises(ValueError):f.batch_law(f.Material(),np.ones((2,3)),(np.ones((2,3)),np.ones((2,3))))


if __name__=='__main__':unittest.main()
