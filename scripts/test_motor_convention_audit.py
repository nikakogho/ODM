import unittest
from scripts import motor_convention_audit as audit


class Tests(unittest.TestCase):
    def test_power_balance_in_motoring_and_regeneration(self):
        for rpm in (0.,3250.,6500.,8000.):
            r=audit.point(voltage=48.,resistance=.15,kt=.07,viscous=.0001,rpm=rpm,resistance_convention='equivalent_terminal')
            self.assertAlmostEqual(r['power_residual_W'],0.,places=10)
            self.assertGreaterEqual(r['copper_W'],0.)
    def test_rejects_phase_convention_and_bad_values(self):
        args=dict(voltage=48.,resistance=.15,kt=.07,viscous=.0001,rpm=3250.,resistance_convention='equivalent_terminal')
        for key,value in (('resistance_convention','phase'),('resistance',0.),('kt',float('nan')),('viscous',-1.)):
            with self.assertRaises(ValueError):audit.point(**{**args,key:value})
    def test_no_load_matches_zero_shaft_torque(self):
        args=dict(voltage=48.,resistance=.15,kt=.07,viscous=.0001)
        n=audit.no_load(**args)
        r=audit.point(**args,rpm=n['rpm'],resistance_convention='equivalent_terminal')
        self.assertAlmostEqual(r['shaft_torque_Nm'],0.,places=12)
        self.assertAlmostEqual(r['current_A'],n['current_A'],places=12)


if __name__=='__main__':unittest.main()
