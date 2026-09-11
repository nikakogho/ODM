import unittest
from dataclasses import asdict,replace
import numpy as np
from scripts.run_supported_flux_reference import fixture
from scripts.supported_linear_oracle import response


class LinearOracleTests(unittest.TestCase):
    def test_zero_motion_and_consistent_total_mass(self):
        m,_=fixture(8);y,row=response(asdict(m),.1,0.);np.testing.assert_array_equal(y,np.zeros(4));self.assertAlmostEqual(np.sum(row['mass']),160.+.45+.015*25,places=12)

    def test_undamped_energy_conserved_damping_dissipates(self):
        m,_=fixture(8);undamped=replace(m,environment=replace(m.environment,damping=0.));_,a=response(asdict(undamped),.1,.01);_,b=response(asdict(m),.1,.01)
        self.assertLess(abs(a['final_energy']-a['initial_energy']),1e-12);self.assertLess(b['final_energy'],b['initial_energy'])


if __name__=='__main__':unittest.main()
