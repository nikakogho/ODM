import unittest
from simulation.src.odm_sim import r07_motor_gear as m


class MotorGearTests(unittest.TestCase):
    def test_motor_power_conjugacy_four_quadrants(self):
        model=m.Model()
        for current in (-20,0,20):
            for omega in (-100,0,100):
                p=m.motor_port(model,current,omega,25,48)
                self.assertAlmostEqual(p['electrical_power'],p['mechanical_power']+p['copper'])

    def test_deadband_and_contact_passivity(self):
        model=m.Model()
        self.assertEqual(m.mesh(model,0,100)['torque'],0)
        for delta in (-.1,.1):
            for rate in (-100,-1,0,1,100):
                self.assertGreaterEqual(m.mesh(model,delta,rate)['loss'],0)

    def test_thermal_derating_and_voltage_limit(self):
        model=m.Model()
        self.assertEqual(m.motor_port(model,100,0,100,48)['current'],0)
        self.assertAlmostEqual(m.motor_port(model,100,0,90,48)['current'],50)
        self.assertLessEqual(m.motor_port(model,100,600,25,48)['voltage'],48)
        with self.assertRaises(m.EnergyError): m.motor_port(model,0,10000,25,48)

    def test_coupled_total_energy(self):
        model=m.Model(backlash=0); s=m.initial(model)
        for _ in range(1000): s=m.step(model,s,5,.1,48,.0001)
        _,row=m.evaluate(model,s,5,.1,48)
        self.assertLess(abs(row['mechanical']+row['thermal']-s[6]+s[7]+s[8]),1e-7)
        self.assertGreater(s[4],model.ambient); self.assertGreater(s[5],model.ambient)

    def test_zero_drive_rest_and_bad_inputs(self):
        model=m.Model(); s=m.initial(model)
        self.assertEqual(m.step(model,s,0,0,48,.001),s)
        with self.assertRaises(m.EnergyError): m.Model(kv=190)
        with self.assertRaises(m.EnergyError): m.step(model,s,0,0,48,.1)


if __name__=='__main__': unittest.main()
