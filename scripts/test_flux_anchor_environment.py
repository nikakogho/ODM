import unittest
import numpy as np
from scripts import flux_anchor_environment as e,ale_flux_reel as j


class AnchorEnvironmentTests(unittest.TestCase):
    def test_force_potential_and_heat_power(self):
        m=j.Model();y=j.initial(m);env=e.Environment();rng=np.random.default_rng(2409)
        for _ in range(20):
            y[8:14]=rng.normal(size=6);row=e.evaluate(env,y);eps=1e-6;plus=y.copy();minus=y.copy();plus[8:11]+=eps*y[11:14];minus[8:11]-=eps*y[11:14]
            potential_rate=(e.evaluate(env,plus)['potential']-e.evaluate(env,minus)['potential'])/(2*eps)
            np.testing.assert_allclose(potential_rate+row['heat_rate']+row['power'],0.,atol=3e-4,rtol=0.);self.assertGreaterEqual(row['heat_rate'],0.)

    def test_ale_force_receipt_matches_environment_power(self):
        m=j.Model(gravity=(0.,-9.81,0.));y=j.initial(m);env=e.Environment(anchor=tuple(map(float,y[8:11])));row=e.evaluate(env,y);dy,mechanics=j.evaluate(m,y,forces=row['forces'])
        self.assertAlmostEqual(mechanics['external_power'],row['power'],places=12)
        self.assertAlmostEqual(row['power']+row['heat_rate'],0.,places=12)

    def test_invalid_physical_parameters(self):
        for params in (dict(stiffness=0.),dict(damping=-1.),dict(anchor=(0.,0.)),dict(anchor=(0.,float('nan'),0.))):
            with self.assertRaises(ValueError):e.Environment(**params)


if __name__=='__main__':unittest.main()
