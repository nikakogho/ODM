import unittest
from scripts.motor_hold_reference import initial,h


class MotorHoldTests(unittest.TestCase):
    def test_motor_mesh_and_dc_bus_balance(self):
        m,s,duty,row=initial();dy,data=h.drive.evaluate(m,s.physical,duty,caps=(1000.,0.));size=14+6*m.mechanical.cells
        self.assertEqual(data['modes'],(0,2));self.assertLess(abs(dy[7]),1e-9)
        for index in (size,size+1,size+2,size+4):self.assertLess(abs(dy[index]),1e-8)
        self.assertLess(dy[size+5],0.);self.assertGreater(row['resistive_power_W'],0.)

    def test_ratio_scaling_is_not_free_power(self):
        a=initial(16.)[3];b=initial(32.)[3]
        self.assertAlmostEqual(a['phase_current_A'],2*b['phase_current_A'],places=10);self.assertAlmostEqual(a['resistive_power_W'],4*b['resistive_power_W'],places=8)


if __name__=='__main__':unittest.main()
