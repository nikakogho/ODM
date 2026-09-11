import unittest
import numpy as np
from scripts.drive_port_observations import observe,Limits,geared


class PortObservationTests(unittest.TestCase):
    def test_random_kvl_kcl_and_unknown_limits(self):
        rng=np.random.default_rng(4);m=geared.Model()
        for isolated in (False,True):
            for _ in range(20):
                y=np.r_[rng.normal(size=4),50.,51.];row=observe(m,y,.3,isolated=isolated,dump=True)
                self.assertLess(abs(row['motor_kvl_residual']),1e-12);self.assertLess(abs(row['bus_kcl_residual']),1e-12);self.assertEqual(set(row['limits'].values()),{'unknown'})

    def test_bus_voltage_is_not_a_motor_terminal_voltage_bound(self):
        row=observe(geared.Model(),[-100.,0.,0.,0.,50.,50.],0.,isolated=True,limits=Limits(motor_terminal_voltage_V=80.))
        self.assertEqual(row['motor_terminal_voltage_V'],200.);self.assertEqual(row['limits']['motor_terminal_voltage_V'],'exceeds_declared_limit');self.assertEqual(row['inductor_energy_J'],5.)


if __name__=='__main__':unittest.main()
