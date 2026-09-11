import unittest
import numpy as np
from scripts import implicit_supported_flux as solver


class ImplicitSupportedTests(unittest.TestCase):
    def test_under_capacity_brake_is_not_algebraically_locked(self):
        row=solver.run(cells=4,duration=.0001,tolerance=1e-8,capacity=100.)
        self.assertEqual(row['modes'],(2,1));self.assertGreater(row['final_state'][6],1.);self.assertGreater(row['final_state'][14+24+14],0.);self.assertLess(abs(row['energy_error']),1e-6)

    def test_disturbed_short_run_has_positive_physical_heat_and_fixed_brake(self):
        row=solver.run(cells=4,duration=.0001,tolerance=1e-8,velocity=.01);y=row['final_state'];size=14+24
        self.assertEqual(y[6],1.);self.assertEqual(y[7],0.);self.assertGreater(y[-1],0.);self.assertTrue(np.all(np.asarray(y[size+6:size+15])>=0.));self.assertLess(abs(row['energy_error']),1e-6)

    def test_invalid_input_is_not_solver_failure(self):
        for params in ({'duration':0.},{'duration':float('nan')},{'tolerance':0.},{'velocity':True},{'method':'madeup'}):
            with self.subTest(params=params),self.assertRaises(ValueError):solver.run(**params)


if __name__=='__main__':unittest.main()
