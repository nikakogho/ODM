import unittest
import numpy as np
from scripts import inventory_kernel as k


class InventoryKernelTests(unittest.TestCase):
    def test_reference_parity(self):
        rng=np.random.default_rng(263)
        for i in range(40):
            m=k.reference.Model(dry_mass=float(rng.uniform(20,160)),drum_center=tuple(rng.normal(size=3)*.1),gravity=(.1,-9.81,.2))
            q=rng.normal(size=9)*.1;q[6]=rng.uniform(.1,24.9);v=rng.normal(size=9);force=rng.normal(size=9)
            active=None if i%2 else [0,1,2,6,7,8]
            if active is not None:v[3:6]=0.
            a,ar=k.acceleration(m,q,v,force,active);b,br=k.reference.acceleration(m,q,v,force,active)
            np.testing.assert_allclose(k.matrix(k.parameters(m),q),k.reference.mass(m,q),atol=1e-12,rtol=1e-12)
            np.testing.assert_allclose(a,b,atol=1e-8,rtol=1e-10);np.testing.assert_allclose(ar['constraint_reaction'],br['constraint_reaction'],atol=1e-8,rtol=1e-10)
            self.assertLess(abs(ar['energy_identity_error']),1e-8)


if __name__=='__main__':unittest.main()
