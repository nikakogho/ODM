import math
import unittest
from scripts import n10_regen_scenario_screen as a


class Tests(unittest.TestCase):
    def point(self,**kw):
        args=dict(mass_kg=120.,radius_m=.06,speed_m_s=.5,ratio=25.,
            kt=60/(2*math.pi*140),resistance_ohm=.16,motor_viscous=.0001,
            output_viscous=.0001,loss_fraction=.06,auxiliary_W=2.)
        return a.point(**(args|kw))

    def test_lossless_power_and_torque(self):
        r=self.point(resistance_ohm=0.,motor_viscous=0.,output_viscous=0.,loss_fraction=0.,auxiliary_W=0.)
        self.assertAlmostEqual(r['bus_power_W'],-120*9.81*.5)
        self.assertAlmostEqual(r['current_A'],r['mesh_Nm']/(25*r['kt']))

    def test_energy_partition(self):
        r=self.point();omega=r['speed_m_s']/r['radius_m']
        loss=r['loss_fraction']*abs(r['mesh_Nm'])*omega+r['output_viscous']*omega**2+r['motor_viscous']*(25*omega)**2
        self.assertAlmostEqual(r['gravity_W']+r['motor_mechanical_W'],loss)
        self.assertAlmostEqual(r['bus_power_W'],r['motor_mechanical_W']+r['copper_W']+2.)

    def test_slow_descent_consumes_while_faster_regenerates(self):
        self.assertFalse(self.point(speed_m_s=.1)['regeneration_expected'])
        self.assertTrue(self.point()['regeneration_expected'])
        self.assertGreater(self.point(speed_m_s=0.)['bus_power_W'],0.)

    def test_domain(self):
        for kw in ({'speed_m_s':-1.},{'radius_m':0.},{'kt':float('nan')},
                   {'ratio':True},{'auxiliary_W':float('inf')},{'loss_fraction':.6},
                   {'output_viscous':1e6}):
            with self.assertRaises(ValueError):self.point(**kw)


if __name__=='__main__':unittest.main()
